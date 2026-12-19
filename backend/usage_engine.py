"""
SmartLPG Calendar-Aware Usage Engine (100% software, no sensors).

The ML model gives a household's *base* burn rate (kg/day on a normal day).
This engine turns that single number into a day-by-day simulation:

    burn(day) = base_rate x household_correction x day_factor(day)

    day_factor = weekday pattern x festivals x school vacations x user events
                 (a daily check-in, when present, replaces all of these for that day)

    remaining_now  = gas at last anchor - sum of burn(day) since the anchor
    depletion date = walk forward day by day (using upcoming events) until 0 kg

The "anchor" is the last point where the gas level was known: cylinder
installation, a manual level check (bathroom scale / wet-cloth test) or a
simulated cooking session.  Every time the household tells us the real
outcome (level check, cylinder ran out) we compare it with what we predicted
and update `household_correction`, so predictions become personal over time.
"""
import json
import math
import os
import random
from datetime import date, datetime, time, timedelta

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
CALENDAR_PATH = os.path.join(DATA_DIR, "calendar_events.json")
DT_FMT = "%Y-%m-%d %H:%M:%S"

# Daily check-in answers -> share of a normal day's gas use
CHECKIN_LEVELS = {
    "none": (0.0, "Didn't cook (check-in)"),
    "less": (0.6, "Cooked less (check-in)"),
    "normal": (1.0, "Normal cooking (check-in)"),
    "more": (1.4, "Cooked more (check-in)"),
}

# Weekend cooking is heavier. Normalised so a full week averages to 1.0,
# because the ML base rate already represents an average day.
_RAW_WEEKDAY = {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 1.05, 6: 1.15}
_WEEK_MEAN = sum(_RAW_WEEKDAY.values()) / 7.0
WEEKDAY_FACTORS = {k: v / _WEEK_MEAN for k, v in _RAW_WEEKDAY.items()}

EVENT_TYPES = {
    "guests": {"label": "Guests at home", "needs_people": True},
    "occasion": {"label": "Occasion / function at home", "default_multiplier": 1.5},
    "family_away": {"label": "Family away / travelling", "needs_people": True},
    "eating_out": {"label": "Eating out / less cooking", "default_multiplier": 0.5},
    "fasting": {"label": "Fasting days", "default_multiplier": 0.85},
    "custom": {"label": "Custom change", "default_multiplier": 1.0},
}

# Wet-cloth test / visual estimate -> share of cylinder capacity left
LEVEL_FRACTIONS = {"full": 0.95, "three_quarter": 0.75, "half": 0.5, "quarter": 0.25, "low": 0.1}

MAX_FACTOR = 3.0
DAILY_SIGMA = 0.18          # day-to-day randomness in cooking
HORIZON_DAYS = 240          # how far ahead we simulate
MC_RUNS = 250               # Monte Carlo runs for the forecast range
CORRECTION_MIN, CORRECTION_MAX = 0.5, 2.0

_calendar_cache = None


# ----------------------------------------------------------------- helpers
def load_calendar():
    global _calendar_cache
    if _calendar_cache is None:
        try:
            with open(CALENDAR_PATH, encoding="utf-8") as f:
                _calendar_cache = json.load(f)
        except Exception as e:
            print(f"Calendar file not loaded: {e}")
            _calendar_cache = {"festivals": [], "school_vacations": []}
    return _calendar_cache


def parse_date(s):
    if isinstance(s, datetime):
        return s.date()
    if isinstance(s, date):
        return s
    return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()


def parse_dt(s):
    if not s:
        return None
    if isinstance(s, datetime):
        return s
    s = str(s).replace("T", " ")
    for fmt, n in ((DT_FMT, 19), ("%Y-%m-%d %H:%M", 16), ("%Y-%m-%d", 10)):
        try:
            return datetime.strptime(s[:n], fmt)
        except ValueError:
            continue
    return None


def fmt_dt(dt):
    return dt.strftime(DT_FMT)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def confidence_from_range(p10, p50, p90):
    """Display score (50-99): high when the P10-P90 range is narrow. Not a measured accuracy."""
    return int(round(clamp(100 - 50 * (p90 - p10) / max(1.0, p50), 50, 99)))


def festival_catalog(today=None):
    today = today or date.today()
    out = []
    for f in load_calendar().get("festivals", []):
        upcoming = [parse_date(r[0]) for r in f["dates"] if parse_date(r[1]) >= today]
        out.append({
            "key": f["key"],
            "name": f["name"],
            "multiplier": f["multiplier"],
            "next_date": min(upcoming).isoformat() if upcoming else None,
        })
    return out


def build_calendar_events(festival_keys, school_enabled):
    cal = load_calendar()
    events = []
    keys = {k.strip() for k in (festival_keys or []) if k and k.strip()}
    for f in cal.get("festivals", []):
        if f["key"] not in keys:
            continue
        for start, end in f["dates"]:
            events.append({
                "id": None, "source": "calendar", "event_type": "festival",
                "title": f["name"], "start": parse_date(start), "end": parse_date(end),
                "multiplier": f["multiplier"], "people_delta": None, "festival_key": f["key"],
            })
    if school_enabled:
        for v in cal.get("school_vacations", []):
            for start, end in v["dates"]:
                events.append({
                    "id": None, "source": "calendar", "event_type": "school_vacation",
                    "title": v["name"], "start": parse_date(start), "end": parse_date(end),
                    "multiplier": None, "people_delta": None,
                })
    return events


def normalize_user_event(row):
    e = dict(row)
    e["source"] = "user"
    e["start"] = parse_date(e["start_date"])
    e["end"] = parse_date(e.get("end_date") or e["start_date"])
    if e["end"] < e["start"]:
        e["start"], e["end"] = e["end"], e["start"]
    return e


# --------------------------------------------------------------- household
class Household:
    def __init__(self, base_rate, correction=1.0, calibration_count=0, family_size=4,
                 children=0, events=None, checkins=None, festivals=None, school_enabled=True):
        self.base_rate = max(0.05, float(base_rate or 0.42))
        self.correction = clamp(float(correction or 1.0), CORRECTION_MIN, CORRECTION_MAX)
        self.calibration_count = int(calibration_count or 0)
        self.family_size = max(1, int(family_size or 1))
        self.children = max(0, int(children or 0))
        self.user_events = [normalize_user_event(e) for e in (events or [])]
        self.checkins = {parse_date(k): v for k, v in (checkins or {}).items()}
        self.festivals = list(festivals or [])
        self.calendar_events = build_calendar_events(self.festivals, bool(school_enabled) and self.children > 0)
        self._cache = {}

    @property
    def rate(self):
        return self.base_rate * self.correction

    def all_events(self):
        return self.calendar_events + self.user_events

    def event_multiplier(self, ev, d):
        t = ev["event_type"]
        if t == "school_vacation":
            # Children eat lunch at home on school days during vacations
            if d.weekday() >= 5 or self.children <= 0:
                return 1.0
            return 1.0 + 0.25 * self.children / self.family_size
        if ev.get("multiplier") not in (None, ""):
            return max(0.0, float(ev["multiplier"]))
        n = int(ev.get("people_delta") or 0)
        if t == "guests":
            return 1.0 + 0.8 * max(1, n) / self.family_size
        if t == "family_away":
            away = n if n > 0 else self.family_size
            if away >= self.family_size:
                return 0.0
            return max(0.0, 1.0 - 0.9 * away / self.family_size)
        return EVENT_TYPES.get(t, {}).get("default_multiplier", 1.0)

    def day_factor(self, d):
        """Returns (factor, reasons) for one calendar day."""
        if d in self._cache:
            return self._cache[d]
        if d in self.checkins:
            f, label = CHECKIN_LEVELS.get(self.checkins[d], (1.0, "Check-in"))
            res = (f, [label])
        else:
            f = WEEKDAY_FACTORS[d.weekday()]
            reasons = ["Weekend"] if d.weekday() >= 5 else []
            for ev in self.all_events():
                if ev["start"] <= d <= ev["end"]:
                    m = self.event_multiplier(ev, d)
                    if abs(m - 1.0) > 1e-9:
                        f *= m
                        reasons.append(ev["title"])
            res = (clamp(f, 0.0, MAX_FACTOR), reasons)
        self._cache[d] = res
        return res

    def burn_on(self, d):
        f, reasons = self.day_factor(d)
        return self.rate * f, f, reasons

    def consumed_between(self, start, end):
        """kg used between two datetimes, integrating day by day."""
        if not start or not end or end <= start:
            return 0.0
        total, t = 0.0, start
        while t < end:
            day_end = datetime.combine(t.date() + timedelta(days=1), time.min)
            seg_end = min(day_end, end)
            frac = (seg_end - t).total_seconds() / 86400.0
            total += self.burn_on(t.date())[0] * frac
            t = seg_end
        return total

    def project(self, remaining_kg, now):
        """Deterministic forward walk. Returns (depletion_datetime | None, daily series)."""
        rem, t, series = max(0.0, remaining_kg), now, []
        for _ in range(HORIZON_DAYS):
            d = t.date()
            day_end = datetime.combine(d + timedelta(days=1), time.min)
            frac = (day_end - t).total_seconds() / 86400.0
            burn, f, reasons = self.burn_on(d)
            use = burn * frac
            if use > 0 and use >= rem:
                hit = t + timedelta(days=frac * rem / use)
                series.append({"date": d.isoformat(), "remaining_kg": 0.0, "burn_kg": round(burn, 3),
                               "factor": round(f, 2), "reasons": reasons})
                return hit, series
            rem -= use
            series.append({"date": d.isoformat(), "remaining_kg": round(rem, 3), "burn_kg": round(burn, 3),
                           "factor": round(f, 2), "reasons": reasons})
            t = day_end
        return None, series

    def forecast_range(self, remaining_kg, now, seed=0):
        """Monte Carlo: P10 / P50 / P90 days until empty."""
        plan, t = [], now
        for _ in range(HORIZON_DAYS):
            d = t.date()
            day_end = datetime.combine(d + timedelta(days=1), time.min)
            plan.append(((day_end - t).total_seconds() / 86400.0, self.burn_on(d)[0]))
            t = day_end
        rng = random.Random(seed)
        corr_sigma = 0.25 / math.sqrt(1 + self.calibration_count) + 0.04
        results = []
        for _ in range(MC_RUNS):
            c = math.exp(rng.gauss(0, corr_sigma) - corr_sigma ** 2 / 2)
            rem, elapsed, done = remaining_kg, 0.0, False
            for frac, burn in plan:
                use = burn * c * math.exp(rng.gauss(0, DAILY_SIGMA) - DAILY_SIGMA ** 2 / 2) * frac
                if use > 0 and use >= rem:
                    elapsed += frac * rem / use
                    done = True
                    break
                rem -= use
                elapsed += frac
            results.append(elapsed if done else float(HORIZON_DAYS))
        results.sort()

        def q(p):
            return results[min(len(results) - 1, int(p * len(results)))]
        return q(0.1), q(0.5), q(0.9)


# ------------------------------------------------------------- DB loading
def _profile(conn):
    row = conn.execute("SELECT * FROM user_profile ORDER BY id ASC LIMIT 1").fetchone()
    return dict(row) if row else {}


def _cylinder(conn):
    row = conn.execute("SELECT * FROM cylinder_status ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row) if row else None


def profile_base_rate(prof):
    """ML base burn rate (kg/day) from the 5-step household profile."""
    from backend.ml_model import predict_multi_factor_consumption
    p = prof or {}
    return predict_multi_factor_consumption(
        adults_count=int(p.get("adults_count") or 2),
        children_count=int(p.get("children_count") or 0),
        meals_per_day=int(p.get("cooking_meals_per_day") or 3),
        cooking_days_per_week=int(p.get("cooking_days_per_week") or 7),
        avg_meal_minutes=p.get("avg_time_per_meal") or "20",
        flame_intensity=p.get("flame_intensity") or "Medium Flame",
        foods_cooked=p.get("frequently_cooked_foods") or "",
        extra_appliances=p.get("extra_appliances") or "",
        extra_weekly_hours=float(p.get("extra_weekly_hours") or 0.0),
        use_pressure_cooker=bool(int(p.get("use_pressure_cooker", 1) or 0)),
        use_saving_lids=bool(int(p.get("use_saving_lids", 1) or 0)),
        cook_in_batches=bool(int(p.get("cook_in_batches", 1) or 0)),
        reheat_on_stove=bool(int(p.get("reheat_on_stove", 0) or 0)),
        cylinder_capacity=float(p.get("cylinder_capacity") or 14.2),
    )


def load_household(conn, prof=None, cyl=None):
    prof = prof if prof is not None else _profile(conn)
    cyl = cyl if cyl is not None else _cylinder(conn)
    events = [dict(r) for r in conn.execute("SELECT * FROM usage_events").fetchall()]
    checkins = {r["checkin_date"]: r["level"] for r in
                conn.execute("SELECT checkin_date, level FROM daily_checkins").fetchall()}
    festivals = [k for k in str(prof.get("celebrated_festivals") or "").split(",") if k.strip()]
    adults = int(prof.get("adults_count") or 2)
    children = int(prof.get("children_count") or 0)
    base = (cyl or {}).get("burn_rate_kg_per_day") or prof_rate_safe(prof)
    return Household(
        base_rate=base,
        correction=prof.get("household_correction") or 1.0,
        calibration_count=prof.get("calibration_count") or 0,
        family_size=max(1, adults + children),
        children=children,
        events=events,
        checkins=checkins,
        festivals=festivals,
        school_enabled=int(prof.get("school_calendar_enabled", 1) or 0),
    )


def prof_rate_safe(prof):
    try:
        return profile_base_rate(prof)
    except Exception:
        return 0.42


def cylinder_anchor(cyl):
    anchor = parse_dt(cyl.get("anchor_at")) or parse_dt(cyl.get("installed_date")) or datetime.now()
    return anchor, float(cyl.get("current_gas_weight") or 0.0)


def snapshot(conn, now=None):
    """Current computed state of the active cylinder."""
    now = now or datetime.now()
    prof = _profile(conn)
    cyl = _cylinder(conn)
    if not cyl:
        return None
    hh = load_household(conn, prof, cyl)
    anchor_at, anchor_gas = cylinder_anchor(cyl)
    consumed = hh.consumed_between(anchor_at, now) if now > anchor_at else 0.0
    remaining = max(0.0, anchor_gas - consumed)
    measured_gas = cyl.get("measured_gas_kg")
    measured_gas = float(measured_gas) if measured_gas is not None else float(cyl.get("initial_gas_weight") or anchor_gas)
    measured_at = parse_dt(cyl.get("measured_at")) or parse_dt(cyl.get("installed_date")) or anchor_at
    return {"now": now, "profile": prof, "cylinder": cyl, "household": hh,
            "anchor_at": anchor_at, "anchor_gas": anchor_gas,
            "consumed_since_anchor": consumed, "remaining_kg": remaining,
            # predicted use since the last *measured* level (survives profile saves / materialize)
            "measured_at": measured_at, "measured_gas": measured_gas,
            "predicted_used_since_measured": max(0.0, measured_gas - remaining)}


def materialize(conn, now=None):
    """Freeze the computed remaining gas as a new anchor (before changing base rate etc.)."""
    snap = snapshot(conn, now)
    if not snap:
        return None
    conn.execute("UPDATE cylinder_status SET current_gas_weight = ?, anchor_at = ? WHERE id = ?",
                 (round(snap["remaining_kg"], 4), fmt_dt(snap["now"]), snap["cylinder"]["id"]))
    return snap


def _update_correction(conn, prof, target, weight, now):
    old = float(prof.get("household_correction") or 1.0)
    target = clamp(target, CORRECTION_MIN, CORRECTION_MAX)
    new = clamp(old * (1 - weight) + target * weight, CORRECTION_MIN, CORRECTION_MAX)
    count = int(prof.get("calibration_count") or 0) + 1
    conn.execute("UPDATE user_profile SET household_correction = ?, calibration_count = ?, last_calibrated_at = ? WHERE id = ?",
                 (round(new, 4), count, fmt_dt(now), prof["id"]))
    return old, new, count


# --------------------------------------------------------- user feedback
def apply_level_check(conn, method, value, now=None):
    """
    method 'scale'     -> value = gross weight on a bathroom scale (kg)
    method 'wet_cloth' -> value = one of LEVEL_FRACTIONS keys
    Resets the anchor to the measured level and (if enough gas was used since
    the last anchor) recalibrates the household correction factor.
    """
    snap = snapshot(conn, now)
    if not snap:
        raise ValueError("No active cylinder")
    cyl, prof, now = snap["cylinder"], snap["profile"], snap["now"]
    capacity = float(cyl.get("initial_gas_weight") or 14.2)
    if method == "scale":
        gross = float(value)
        measured = gross - float(cyl.get("tare_weight") or 15.3)
        if measured < -0.5 or measured > capacity + 1.0:
            raise ValueError(f"A gross weight of {gross} kg doesn't fit this cylinder "
                             f"(tare {cyl.get('tare_weight')} kg + up to {capacity} kg gas).")
        weight, min_used = 0.35, 0.8
    elif method == "wet_cloth":
        if value not in LEVEL_FRACTIONS:
            raise ValueError("Unknown level")
        measured = LEVEL_FRACTIONS[value] * capacity
        weight, min_used = 0.15, 2.5
    else:
        raise ValueError("method must be 'scale' or 'wet_cloth'")
    measured = clamp(measured, 0.0, capacity)

    predicted_remaining = snap["remaining_kg"]
    used_pred = snap["predicted_used_since_measured"]
    used_actual = snap["measured_gas"] - measured
    calibration = None
    if used_pred >= min_used and used_actual > 0:
        target = snap["household"].correction * used_actual / used_pred
        old, new, count = _update_correction(conn, prof, target, weight, now)
        calibration = {"old_correction": round(old, 3), "new_correction": round(new, 3), "calibration_count": count}

    conn.execute("""INSERT INTO level_checks (cylinder_id, checked_at, method, input_value, measured_kg, predicted_kg)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                 (cyl["id"], fmt_dt(now), method, str(value), round(measured, 3), round(predicted_remaining, 3)))
    conn.execute("""UPDATE cylinder_status SET current_gas_weight = ?, anchor_at = ?,
                    measured_gas_kg = ?, measured_at = ? WHERE id = ?""",
                 (round(measured, 4), fmt_dt(now), round(measured, 4), fmt_dt(now), cyl["id"]))
    return {"measured_kg": round(measured, 2), "predicted_kg": round(predicted_remaining, 2),
            "difference_kg": round(measured - predicted_remaining, 2), "calibration": calibration}


def close_cylinder_cycle(conn, reason, now=None, calibrate=False):
    """
    Records the life of the active cylinder in cylinder_cycles.
    reason 'ran_out' -> exact ground truth: all gas since the anchor was used, so
    the household correction is recalibrated.
    """
    snap = snapshot(conn, now)
    if not snap:
        return None
    cyl, prof, now = snap["cylinder"], snap["profile"], snap["now"]
    installed = parse_dt(cyl.get("installed_date")) or snap["anchor_at"]
    days = max(0.1, (now - installed).total_seconds() / 86400.0)
    capacity = float(cyl.get("initial_gas_weight") or 14.2)
    used = capacity if reason == "ran_out" else max(0.0, capacity - snap["remaining_kg"])
    calibration = None
    if calibrate and snap["predicted_used_since_measured"] >= 1.0:
        # Cylinder is empty: everything since the last measured level was really used
        target = snap["household"].correction * snap["measured_gas"] / snap["predicted_used_since_measured"]
        old, new, count = _update_correction(conn, prof, target, 0.4, now)
        calibration = {"old_correction": round(old, 3), "new_correction": round(new, 3), "calibration_count": count}
    conn.execute("""INSERT INTO cylinder_cycles (cylinder_serial, installed_date, ended_at, end_reason,
                    capacity_kg, used_kg, days_lasted, avg_daily_kg, predicted_remaining_kg)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                 (cyl.get("cylinder_serial"), cyl.get("installed_date"), fmt_dt(now), reason,
                  capacity, round(used, 3), round(days, 1), round(used / days, 4), round(snap["remaining_kg"], 3)))
    return {"days_lasted": round(days, 1), "used_kg": round(used, 2), "avg_daily_kg": round(used / days, 3),
            "predicted_remaining_kg": round(snap["remaining_kg"], 2), "calibration": calibration}


# ------------------------------------------------------------- analytics
def build_analytics(conn, now=None):
    """Everything the dashboard needs about the active cylinder."""
    snap = snapshot(conn, now)
    if not snap:
        return None
    prof, cyl, hh, now = snap["profile"], snap["cylinder"], snap["household"], snap["now"]
    remaining = snap["remaining_kg"]
    capacity = float(prof.get("cylinder_capacity") or cyl.get("initial_gas_weight") or 14.2)
    price = float(prof.get("current_refill_price") or 858.0)
    lead = int(prof.get("lead_time_days") or 3)

    hit, series = hh.project(remaining, now)
    days_remaining = ((hit - now).total_seconds() / 86400.0) if hit else float(HORIZON_DAYS)
    if remaining <= 0:
        days_remaining, hit = 0.0, now
    depletion = hit or (now + timedelta(days=HORIZON_DAYS))
    p10, p50, p90 = hh.forecast_range(remaining, now, seed=int(now.strftime("%Y%m%d")) + int(cyl["id"])) \
        if remaining > 0 else (0.0, 0.0, 0.0)

    # Book early enough for the pessimistic (P10) end of the range
    safe_days = min(days_remaining, p10) if remaining > 0 else 0.0
    rec_booking = now + timedelta(days=max(0.0, safe_days - lead))
    avg_rate = remaining / days_remaining if days_remaining > 0 else hh.rate
    today_burn = hh.burn_on(now.date())[0]

    confidence = confidence_from_range(p10, p50, p90)

    cost_per_kg = price / capacity if capacity else 60.0
    daily_cost = round(avg_rate * cost_per_kg, 2)

    # Upcoming events that change the forecast before the cylinder runs out
    horizon_end = depletion.date() + timedelta(days=7)
    upcoming = []
    for ev in sorted(hh.all_events(), key=lambda e: e["start"]):
        if ev["end"] >= now.date() and ev["start"] <= horizon_end:
            m = hh.event_multiplier(ev, max(ev["start"], now.date()))
            if ev["event_type"] == "school_vacation":
                m = 1.0 + 0.25 * hh.children / hh.family_size
            if abs(m - 1.0) < 1e-9:
                continue
            upcoming.append({"title": ev["title"], "event_type": ev["event_type"], "source": ev["source"],
                             "start_date": ev["start"].isoformat(), "end_date": ev["end"].isoformat(),
                             "multiplier": round(m, 2), "id": ev.get("id")})

    # Warn if the recommended delivery lands on days when the family is away
    delivery_day = (rec_booking + timedelta(days=lead)).date()
    delivery_conflict = None
    for ev in hh.user_events:
        if ev["event_type"] == "family_away" and ev["start"] <= delivery_day <= ev["end"] \
                and hh.event_multiplier(ev, delivery_day) == 0.0:
            delivery_conflict = (f"Expected delivery on {delivery_day.strftime('%d %b')} falls while the family is away "
                                 f"({ev['title']}). Book earlier or ask for a delivery after {ev['end'].strftime('%d %b')}.")
            break

    days_r = round(days_remaining, 1)
    kg = round(remaining, 2)
    notes = [u["title"] for u in upcoming if u["start_date"] <= depletion.date().isoformat()]
    note_txt = f" Forecast includes: {', '.join(notes[:3])}." if notes else ""
    if days_remaining <= lead:
        urgency, refill_needed = "CRITICAL", True
        msg = f"CRITICAL: Only {days_r} days of gas remaining ({kg} kg). Book immediately to prevent outage!{note_txt}"
    elif min(days_remaining, p10) <= lead + 2.5:
        urgency, refill_needed = "WARNING", True
        msg = (f"REFILL RECOMMENDED: Gas reserve down to {kg} kg (~{days_r} days, could be as little as "
               f"{round(p10, 1)}). Delivery takes ~{lead} days.{note_txt}")
    else:
        urgency, refill_needed = "NORMAL", False
        msg = (f"Adequate Gas Reserve: {kg} kg remaining (~{days_r} days). "
               f"Next refill suggested by {rec_booking.strftime('%d %b %Y')}.{note_txt}")

    def d_fmt(offset):
        return (now + timedelta(days=offset)).strftime("%d %b")

    return {
        "current_gas_kg": kg,
        "percentage_remaining": round(clamp(remaining / capacity * 100 if capacity else 0, 0, 100), 1),
        "daily_burn_rate_kg": round(avg_rate, 3),
        "base_burn_rate_kg": round(hh.base_rate, 3),
        "personal_burn_rate_kg": round(hh.rate, 3),
        "today_burn_kg": round(today_burn, 3),
        "days_remaining": days_r,
        "depletion_date": depletion.strftime("%Y-%m-%d"),
        "depletion_date_formatted": depletion.strftime("%d %b %Y"),
        "forecast_range": {
            "p10_days": round(p10, 1), "p50_days": round(p50, 1), "p90_days": round(p90, 1),
            "earliest": d_fmt(p10), "likely": d_fmt(p50), "latest": d_fmt(p90),
            "label": f"{d_fmt(p10)} – {d_fmt(p90)}",
        },
        "recommended_booking_date": rec_booking.strftime("%Y-%m-%d"),
        "recommended_booking_date_formatted": rec_booking.strftime("%d %b %Y"),
        "lead_time_days": lead,
        "urgency": urgency,
        "alert_message": msg,
        "refill_needed": refill_needed,
        "estimated_full_cycle_days": round(capacity / hh.rate, 1),
        "confidence_score": confidence,
        "refill_price_inr": price,
        "daily_cost_inr": daily_cost,
        "weekly_cost_inr": round(daily_cost * 7, 2),
        "monthly_cost_inr": round(daily_cost * 30, 2),
        "monthly_savings_inr": round(avg_rate * 0.15 * 30 * cost_per_kg, 2),
        "extra_days_saved": round(capacity / (hh.rate * 0.85) - capacity / hh.rate, 1),
        "consumed_since_anchor_kg": round(snap["consumed_since_anchor"], 3),
        "anchor_at": fmt_dt(snap["anchor_at"]),
        "calibration": {
            "correction": round(hh.correction, 3),
            "count": hh.calibration_count,
            "last_calibrated_at": prof.get("last_calibrated_at"),
        },
        "upcoming_events": upcoming[:8],
        "delivery_conflict": delivery_conflict,
        "forecast_series": series[:min(len(series), 120)],
    }


def build_calendar(conn, days_back=6, days_forward=30, now=None):
    """Day strip for the dashboard: expected gas use per day with reasons."""
    now = now or datetime.now()
    snap = snapshot(conn, now)
    hh = snap["household"] if snap else load_household(conn)
    today = now.date()
    out = []
    for i in range(-days_back, days_forward + 1):
        d = today + timedelta(days=i)
        burn, f, reasons = hh.burn_on(d)
        out.append({
            "date": d.isoformat(),
            "weekday": d.strftime("%a"),
            "day": d.day,
            "month": d.strftime("%b"),
            "expected_kg": round(burn, 3),
            "factor": round(f, 2),
            "reasons": reasons,
            "checkin": hh.checkins.get(d),
            "is_past": d < today,
            "is_today": d == today,
        })
    return out


def list_events(conn, start=None, end=None):
    hh = load_household(conn)
    start = parse_date(start) if start else date.today() - timedelta(days=30)
    end = parse_date(end) if end else date.today() + timedelta(days=180)
    out = []
    for ev in sorted(hh.all_events(), key=lambda e: e["start"]):
        if ev["end"] < start or ev["start"] > end:
            continue
        m = hh.event_multiplier(ev, max(ev["start"], date.today()))
        if ev["event_type"] == "school_vacation":
            if hh.children <= 0:
                continue
            m = 1.0 + 0.25 * hh.children / hh.family_size
        out.append({
            "id": ev.get("id"), "source": ev["source"], "event_type": ev["event_type"],
            "type_label": EVENT_TYPES.get(ev["event_type"], {}).get("label")
            or ("Festival" if ev["event_type"] == "festival" else "School vacation"),
            "title": ev["title"], "start_date": ev["start"].isoformat(), "end_date": ev["end"].isoformat(),
            "people_delta": ev.get("people_delta"), "multiplier": round(m, 2),
            "days": (ev["end"] - ev["start"]).days + 1,
        })
    return out
