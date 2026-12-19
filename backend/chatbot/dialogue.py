"""
Dialogue manager for the SmartLPG assistant. Fully offline: no external AI API.

Flow per message:
  1. language = UI choice, else detected from the text (script, then romanised hints)
  2. if a confirmation / verification / follow-up is pending, try to resolve it
  3. leak override -> emergency reply
  4. intent model (TF-IDF + logistic regression) -> handler that reads live app data
  5. general questions -> knowledge-base retrieval
  6. low confidence -> honest fallback + logged in chat_unanswered (never invents answers)

Anything that changes data (booking, events, check-ins, cylinder swap) is proposed
first and only executed after the user taps Confirm or replies yes.
"""
import json
import secrets
from datetime import date, datetime, timedelta

from backend import usage_engine as engine
from backend.chatbot import responses as R
from backend.chatbot import rules, safety
from backend.chatbot.nlu import get_nlu, normalize

INTENT_MIN = 0.30
KB_MIN = 0.45
KB_STRONG = 0.70
DAC_MAX_ATTEMPTS = 3
DAC_LOCK_MINUTES = 10
VERIFIED_MINUTES = 15
SESSION_TTL_HOURS = 12

LEAK_WORDS = ("smell gas", "gas smell", "leak", "leaking", "लीक", "गंध", "बदबू", "ಸೋರಿಕೆ", "ಸೋರುತ್ತಿದೆ",
              "ವಾಸನೆ", "கசிவு", "கசியுது", "వాసన", "లీక్", "lik ho", "smell aa")
WEIGHT_WORDS = {"tare", "tw", "weight", "weighs", "weighed", "scale", "wajan", "vajan", "वजन", "टेयर", "tooka",
                "ತೂಕ", "edai", "எடை", "baruvu", "బరువు"}
QUESTION_WORDS = ("how", "what", "why", "kaise", "kya", "hege", "eppadi", "ela", "कैसे", "ಹೇಗೆ", "எப்படி", "ఎలా")


def ensure_tables(conn):
    conn.execute('''
    CREATE TABLE IF NOT EXISTS chat_sessions (
        session_id TEXT PRIMARY KEY,
        state TEXT NOT NULL DEFAULT '{}',
        updated_at TEXT NOT NULL
    )''')
    conn.execute('''
    CREATE TABLE IF NOT EXISTS chat_unanswered (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message TEXT NOT NULL,
        lang TEXT,
        top_intent TEXT,
        intent_score REAL,
        kb_id TEXT,
        kb_score REAL,
        created_at TEXT NOT NULL
    )''')
    conn.commit()


def _now():
    return datetime.now()


def _fmt_date(s, fmt="%d %b %Y"):
    if not s:
        return "-"
    for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(s)[:19], pattern).strftime(fmt)
        except ValueError:
            continue
    return str(s)


class ChatEngine:
    def __init__(self, get_conn, place_booking, install_cylinder):
        self.get_conn = get_conn
        self.place_booking = place_booking
        self.install_cylinder = install_cylinder
        self.nlu = get_nlu()

    # ------------------------------------------------------------ sessions
    def _load_state(self, conn, sid):
        row = conn.execute("SELECT state, updated_at FROM chat_sessions WHERE session_id = ?", (sid,)).fetchone()
        if not row:
            return {}
        try:
            if _now() - datetime.strptime(row["updated_at"], engine.DT_FMT) > timedelta(hours=SESSION_TTL_HOURS):
                return {}
            return json.loads(row["state"] or "{}")
        except Exception:
            return {}

    def _save_state(self, conn, sid, state):
        conn.execute('''
        INSERT INTO chat_sessions (session_id, state, updated_at) VALUES (?, ?, ?)
        ON CONFLICT(session_id) DO UPDATE SET state = excluded.state, updated_at = excluded.updated_at
        ''', (sid, json.dumps(state), engine.fmt_dt(_now())))
        conn.execute("DELETE FROM chat_sessions WHERE updated_at < ?",
                     (engine.fmt_dt(_now() - timedelta(days=2)),))

    # ------------------------------------------------------------ data
    @staticmethod
    def _profile(conn):
        row = conn.execute("SELECT * FROM user_profile ORDER BY id ASC LIMIT 1").fetchone()
        return dict(row) if row else {}

    @staticmethod
    def _last_booking(conn):
        row = conn.execute("SELECT * FROM bookings ORDER BY id DESC LIMIT 1").fetchone()
        return dict(row) if row else None

    @staticmethod
    def _eligibility(b, lang="en"):
        if not b:
            return True, None
        delivered = b["tracking_step"] >= 5 or b["status"] == "DELIVERED"
        try:
            last = datetime.strptime(b["booking_date"], "%Y-%m-%d")
        except Exception:
            last = _now() - timedelta(days=30)
        elapsed = (_now() - last).days
        if not delivered:
            return False, R.t("lock_transit", lang, booking_id=b["booking_id"], step=b["tracking_step"])
        if elapsed < 25:
            eligible = (last + timedelta(days=25)).strftime("%d %b %Y")
            return False, R.t("lock_gap", lang, date=eligible)
        return True, None

    # ------------------------------------------------------------ entry point
    def handle(self, session_id, message, lang_pref="auto", action=None):
        conn = self.get_conn()
        try:
            ensure_tables(conn)
            sid = session_id if (session_id and len(str(session_id)) <= 64) else secrets.token_hex(12)
            state = self._load_state(conn, sid)
            text = str(message or "").strip()[:500]

            parsed = self.nlu.parse(text) if text else None
            lang = self._pick_lang(lang_pref, parsed, state, text)
            state["lang"] = lang
            state["_last_text"] = text

            out = self._route(conn, state, text, parsed, lang, action)
            out.setdefault("quick_replies", R.QUICK_REPLIES[lang] if not state.get("pending") else [])
            out.update({
                "session_id": sid,
                "lang": lang,
                "speech_lang": R.SPEECH_CODES[lang],
                "pending": bool(state.get("pending")),
            })
            if parsed:
                out["nlu"] = {"intent": parsed["intents"][0][0], "confidence": round(parsed["intents"][0][1], 2),
                              "kb_id": parsed["kb"][0][0]["id"], "kb_score": round(parsed["kb"][0][1], 2),
                              "detected_lang": parsed["lang"]}
            self._save_state(conn, sid, state)
            conn.commit()
            return out
        finally:
            conn.close()

    @staticmethod
    def _pick_lang(pref, parsed, state, text):
        if pref in R.LANG_NAMES:
            return pref
        prev = state.get("lang")
        if not parsed:
            return prev or "en"
        detected, by_script = parsed["lang"], parsed["lang_by_script"]
        if by_script or detected != "en":
            return detected
        # Latin text with no language hints: short replies such as "ok" or "1234"
        # keep the conversation's language, anything longer is treated as English.
        if prev and len(normalize(text).split()) <= 2:
            return prev
        return "en"

    # ------------------------------------------------------------ routing
    def _route(self, conn, state, text, parsed, lang, action):
        words = set(normalize(text).split())
        low = normalize(text)

        # 1) buttons or yes/no for a pending action
        pending = state.get("pending")
        if pending and pending.get("type") == "choose_event":
            out = self._choose_event(conn, state, pending, low, parsed, action, lang)
            if out:
                return out
            state.pop("pending", None)
        elif pending and pending["type"] in ("remove_events", "end_events") and low and \
                (rules.rule_intent(low) or ("",))[0] == "remove_event":
            state.pop("pending", None)   # "cancel the guests" while removing guests is not a "no"
        elif pending:
            if action == "confirm" or (not action and self._is_yes(low, words)):
                state.pop("pending", None)
                return self._execute(conn, pending, lang, state)
            if action == "cancel" or (not action and self._is_no(low, words)):
                state.pop("pending", None)
                return {"reply": R.t("cancelled", lang), "intent": "cancel"}
            if not text:
                return self._confirm_card(R.t("confirm_hint", lang), lang)
            # Anything else: drop the stale proposal and treat as a new message
            state.pop("pending", None)

        if not text and action:   # an old button whose question is no longer open
            return {"reply": R.t("expired", lang), "intent": "expired"}
        if not text:
            name = (self._profile(conn).get("primary_name") or "").split(" ")[0]
            return {"reply": R.t("greet", lang, name=f", {name}" if name else ""), "intent": "greet"}

        top, p = parsed["intents"][0]
        kb_entry, ks = parsed["kb"][0]
        ents = parsed["entities"]

        rule = rules.rule_intent(low)

        # 2) emergency override (asking how to check for a leak is not an emergency; "I smell gas" always is)
        if rule == ("kb", "leak_check") and (rules.NO_LEAK.search(low) or not rules.LEAK_NOW.search(low)):
            state.pop("awaiting", None)
            return self._kb(rule[1], lang)
        if rules.LEAK_NOW.search(low) and not rules.NO_LEAK.search(low):
            state.pop("awaiting", None)
            return self._leak(lang)
        is_question = any(low.startswith(q) or f" {q} " in f" {low} " for q in QUESTION_WORDS)
        if (top == "gas_leak" and p >= 0.40) or (any(w in low for w in LEAK_WORDS) and not is_question and top != "faq"):
            state.pop("awaiting", None)
            return self._leak(lang)

        # 3) follow-ups the bot asked for
        awaiting = state.get("awaiting")
        if awaiting == "dac_verify" and (ents.get("digits4") or ents.get("consumer_number")):
            return self._dac_verify(conn, state, ents, lang)
        if awaiting == "test_code" and ents.get("test_code"):
            state.pop("awaiting", None)
            return self._test_code(ents["test_code"], lang)
        if awaiting == "weight" and len(ents.get("numbers", [])) >= 1:
            state.pop("awaiting", None)
            return self._weight(conn, ents["numbers"], lang)
        if awaiting in ("event_guests", "event_away") and ents.get("start_date"):
            ctx = state.pop("awaiting_ctx", {})
            state.pop("awaiting", None)
            return self._propose_event(state, awaiting.split("_")[1], ents, lang, people=ents.get("people") or ctx.get("people"))
        state.pop("awaiting", None)
        state.pop("awaiting_ctx", None)

        # Removal, negation and questions that the model cannot tell apart
        if rule:
            name, arg = rule
            if name == "kb":
                out = self._kb(arg, lang)
            elif name in ("gas_left", "add_guests"):
                out = getattr(self, f"_i_{name}")(conn, state, ents, lang)
            else:
                out = getattr(self, f"_r_{name}")(conn, state, ents, lang, arg)
            if out:
                return out

        # Two numbers plus a weight word ("tare 15.3 weight 29.4") is always a weight check
        if len(ents.get("numbers", [])) >= 2 and (words & WEIGHT_WORDS):
            return self._weight(conn, ents["numbers"], lang)

        # A bare test code like "B-27" works without a question around it
        if ents.get("test_code") and (top == "test_code" or len(words) <= 3):
            return self._test_code(ents["test_code"], lang)

        # 4) account / action intents
        topical = rules.on_topic(low, [normalize(q) for qs in kb_entry["questions"].values() for q in qs]
                                 + [normalize(k) for k in kb_entry.get("keywords", [])])
        kb_better = topical and ((ks >= KB_STRONG and p < 0.5) or (ks >= 0.6 and p < 0.4))
        if top != "faq" and p >= INTENT_MIN and not kb_better:
            handler = getattr(self, f"_i_{top}", None)
            if handler:
                return handler(conn, state, ents, lang)

        # 5) knowledge base
        if topical and (ks >= KB_MIN or (top == "faq" and ks >= KB_MIN - 0.05)):
            answer = kb_entry["answers"].get(lang) or kb_entry["answers"]["en"]
            return {"reply": answer, "intent": "faq", "kb_id": kb_entry["id"]}

        # 6) honest fallback
        conn.execute('''
        INSERT INTO chat_unanswered (message, lang, top_intent, intent_score, kb_id, kb_score, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (text, lang, top, round(p, 3), kb_entry["id"], round(ks, 3), engine.fmt_dt(_now())))
        return {"reply": R.t("fallback", lang), "intent": "fallback"}

    @staticmethod
    def _is_yes(low, words):
        return low in R.YES_WORDS or (len(words) <= 4 and bool(words & R.YES_WORDS)
                                      and not words & (R.NO_WORDS | {"not"}))

    @staticmethod
    def _is_no(low, words):
        return low in R.NO_WORDS or (len(words) <= 5 and bool(words & R.NO_WORDS))

    @staticmethod
    def _confirm_card(reply, lang, intent=None):
        return {
            "reply": reply,
            "intent": intent,
            "buttons": [
                {"label": R.BUTTONS["confirm"][lang], "action": "confirm", "style": "primary"},
                {"label": R.BUTTONS["cancel"][lang], "action": "cancel", "style": "secondary"},
            ],
            "quick_replies": [],
        }

    def _leak(self, lang):
        return {
            "reply": R.t("leak", lang),
            "intent": "gas_leak",
            "emergency": True,
            "ui": {"open": "leak_sos"},
            "buttons": [{"label": R.BUTTONS["call_1906"][lang], "href": "tel:1906", "style": "danger"}],
        }

    def _kb(self, kb_id, lang):
        e = self.nlu.help.get(kb_id)
        return {"reply": e["answers"].get(lang) or e["answers"]["en"], "intent": "faq", "kb_id": kb_id} if e else None

    # ------------------------------------------------------------ calendar events
    @staticmethod
    def _events(conn, kind="any", ents=None):
        """Current and upcoming events; if there are none, those that ended in the last 6 days."""
        rows = [dict(r) for r in conn.execute("SELECT * FROM usage_events ORDER BY start_date, id").fetchall()]
        if kind != "any":
            rows = [r for r in rows if r["event_type"] == kind]
        if ents and ents.get("start_date"):
            return [r for r in rows if r["start_date"] <= ents["end_date"] and r["end_date"] >= ents["start_date"]]
        today = date.today()
        live = [r for r in rows if r["end_date"] >= today.isoformat()]
        return live or [r for r in rows if r["end_date"] >= (today - timedelta(days=6)).isoformat()]

    @staticmethod
    def _event_label(r, lang):
        name = R.T["event_names"].get(r["event_type"], {}).get(lang) or r["title"]
        if r["event_type"] == "guests" and r.get("people_delta"):
            name = f"{r['people_delta']} {name}"
        a, b = _fmt_date(r["start_date"], "%d %b"), _fmt_date(r["end_date"], "%d %b")
        return f"{name}, {a}" + (f" – {b}" if b != a else "")

    def _numbered(self, rows, lang):
        return "\n".join(f"{i}. {self._event_label(r, lang)}" for i, r in enumerate(rows, 1))

    def _r_list_events(self, conn, state, ents, lang, kind):
        rows = self._events(conn, kind, ents)
        if not rows:
            return {"reply": R.t("events_none", lang), "intent": "list_events"}
        return {"reply": R.t("events_list", lang, lines=self._numbered(rows[:10], lang)), "intent": "list_events"}

    def _r_remove_event(self, conn, state, ents, lang, kind):
        rows = self._events(conn, kind, ents)
        if not rows:
            others = self._events(conn)
            if others:
                return {"reply": R.t("remove_nomatch", lang, lines=self._numbered(others[:10], lang)), "intent": "remove_event"}
            return {"reply": R.t("events_none", lang), "intent": "remove_event"}
        if ents.get("people") and len(rows) > 1:
            rows = [r for r in rows if r.get("people_delta") == ents["people"]] or rows
        if len(rows) == 1 or rules.ALL.search(normalize(self._last_text(state))):
            return self._propose_remove(state, rows, lang)
        rows = rows[:8]
        state["pending"] = {"type": "choose_event", "ids": [r["id"] for r in rows]}
        buttons = [{"label": str(i), "action": f"pick:{i}", "style": "secondary"} for i in range(1, len(rows) + 1)]
        buttons += [{"label": R.BUTTONS["remove_all"][lang], "action": "pick:all", "style": "primary"},
                    {"label": R.BUTTONS["cancel"][lang], "action": "cancel", "style": "secondary"}]
        return {"reply": R.t("remove_which", lang, lines=self._numbered(rows, lang)), "intent": "remove_event",
                "quick_replies": [], "buttons": buttons}

    def _propose_remove(self, state, rows, lang):
        state["pending"] = {"type": "remove_events", "ids": [r["id"] for r in rows]}
        return self._confirm_card(R.t("remove_confirm", lang, what="; ".join(self._event_label(r, lang) for r in rows)),
                                  lang, "remove_event")

    def _choose_event(self, conn, state, pending, low, parsed, action, lang):
        """The user was shown a numbered list of events and picks by number, date or "all"."""
        if action == "cancel" or (not action and low in R.NO_WORDS):
            state.pop("pending", None)
            return {"reply": R.t("cancelled", lang), "intent": "cancel"}
        # Numbers refer to the list as it was shown, even if an event was deleted elsewhere since
        shown = [conn.execute("SELECT * FROM usage_events WHERE id = ?", (i,)).fetchone() for i in pending["ids"]]
        shown = [dict(r) if r else None for r in shown]
        picked = []
        if action and action.startswith("pick:"):
            picked = shown if action == "pick:all" else shown[int(action[5:]) - 1:int(action[5:])]
        elif low:
            ents = parsed["entities"]
            nums = [int(n) for n in low.split() if n.isdigit()]
            if rules.ALL.search(low) or low in ("both", "dono", "eradu", "rendu"):
                picked = shown
            elif ents.get("start_date"):
                picked = [r for r in shown if r and r["start_date"] <= ents["end_date"] and r["end_date"] >= ents["start_date"]]
            elif nums and len(low.split()) <= 6 and all(1 <= n <= len(shown) for n in nums):
                picked = [shown[n - 1] for n in dict.fromkeys(nums)]
        picked = [r for r in picked if r]
        return self._propose_remove(state, picked, lang) if picked else None

    def _r_guests_left(self, conn, state, ents, lang, _):
        today = date.today().isoformat()
        rows = [r for r in self._events(conn, "guests") if r["start_date"] <= today < r["end_date"]]
        if not rows:
            return self._r_remove_event(conn, state, {}, lang, "guests")
        state["pending"] = {"type": "end_events", "ids": [r["id"] for r in rows], "end": today}
        return self._confirm_card(R.t("end_confirm", lang, what="; ".join(self._event_label(r, lang) for r in rows)),
                                  lang, "remove_event")

    def _r_undo(self, conn, state, ents, lang, _):
        row = conn.execute("SELECT * FROM usage_events WHERE id = ?", (state.get("last_event_id") or -1,)).fetchone()
        if row:
            return self._propose_remove(state, [dict(row)], lang)
        return {"reply": R.t("undo_none", lang), "intent": "undo"}

    def _r_remove_checkin(self, conn, state, ents, lang, _):
        day = ents.get("start_date") or date.today().isoformat()
        if not conn.execute("SELECT 1 FROM daily_checkins WHERE checkin_date = ?", (day,)).fetchone():
            return {"reply": R.t("checkin_none", lang, day=_fmt_date(day, "%d %b")), "intent": "remove_checkin"}
        state["pending"] = {"type": "remove_checkin", "date": day}
        return self._confirm_card(R.t("checkin_remove_confirm", lang, day=_fmt_date(day, "%d %b")), lang, "remove_checkin")

    def _r_festival_settings(self, conn, state, ents, lang, _):
        return {"reply": R.t("festival_settings", lang), "intent": "festival_settings"}

    def _r_festival_dates(self, conn, state, ents, lang, _):
        key, today = rules.festival_key(normalize(self._last_text(state))), date.today().isoformat()
        found = []
        for f in engine.load_calendar()["festivals"]:
            nxt = next((d for d in f["dates"] if d[1] >= today), None)
            if nxt and (not key or f["key"] == key):
                found.append((nxt[0], nxt[1], f["name"]))
        if not found:
            return None
        lines = "\n".join(f"• {n}: {_fmt_date(a)}" + (f" – {_fmt_date(b)}" if a != b else "")
                          for a, b, n in sorted(found)[:1 if key else 3])
        return {"reply": R.t("festival_dates", lang, lines=lines), "intent": "festival_dates"}

    def _r_usage_rate(self, conn, state, ents, lang, _):
        a = self._analytics(conn)
        cyl = conn.execute("SELECT initial_gas_weight, installed_date FROM cylinder_status ORDER BY id DESC LIMIT 1").fetchone()
        used = max(0.0, float(cyl["initial_gas_weight"] or 14.2) - a["current_gas_kg"])
        return {"reply": R.t("usage_rate", lang, rate=f"{a['daily_burn_rate_kg']:.2f}", used=f"{used:.1f}",
                             since=_fmt_date(cyl["installed_date"], "%d %b"), cost=f"{a['daily_cost_inr']:.0f}"),
                "intent": "usage_rate"}

    def _r_ack(self, conn, state, ents, lang, _):
        return {"reply": R.t("ack", lang), "intent": "ack"}

    # ------------------------------------------------------------ intent handlers
    def _i_greet(self, conn, state, ents, lang):
        name = (self._profile(conn).get("primary_name") or "").split(" ")[0]
        return {"reply": R.t("greet", lang, name=f", {name}" if name else ""), "intent": "greet"}

    def _i_thanks(self, conn, state, ents, lang):
        return {"reply": R.t("thanks", lang), "intent": "thanks"}

    def _i_goodbye(self, conn, state, ents, lang):
        return {"reply": R.t("goodbye", lang), "intent": "goodbye"}

    def _i_help(self, conn, state, ents, lang):
        return {"reply": R.t("help", lang), "intent": "help"}

    def _i_gas_leak(self, conn, state, ents, lang):
        return self._leak(lang)

    def _i_booking_status(self, conn, state, ents, lang):
        b = self._last_booking(conn)
        if not b:
            return {"reply": R.t("no_booking", lang), "intent": "booking_status"}
        status = R.STATUS_LABELS.get(b["status"], {}).get(lang, b["status"])
        return {
            "reply": R.t("booking_status", lang, booking_id=b["booking_id"], booking_date=_fmt_date(b["booking_date"]),
                         provider=b["provider"], status=status, step=b["tracking_step"],
                         eta=_fmt_date(b["estimated_delivery_date"]), agent=b.get("delivery_agent_name") or "-",
                         agent_phone=b.get("delivery_agent_phone") or "-"),
            "intent": "booking_status",
            "card": {"type": "booking", "booking_id": b["booking_id"], "step": b["tracking_step"]},
        }

    def _i_dac_code(self, conn, state, ents, lang):
        b = self._last_booking(conn)
        if not b:
            return {"reply": R.t("no_booking", lang), "intent": "dac_code"}
        if b["tracking_step"] >= 5 or b["status"] == "DELIVERED":
            return {"reply": R.t("dac_delivered", lang, booking_id=b["booking_id"]), "intent": "dac_code"}
        locked = state.get("dac_locked_until")
        if locked and _now() < datetime.strptime(locked, engine.DT_FMT):
            return {"reply": R.t("dac_locked", lang), "intent": "dac_code"}
        verified = state.get("verified_until")
        if verified and _now() < datetime.strptime(verified, engine.DT_FMT):
            return self._dac_reveal(b, lang)
        # Verification given in the same message ("dac 4821")
        if ents.get("digits4") or ents.get("consumer_number"):
            return self._dac_verify(conn, state, ents, lang)
        state["awaiting"] = "dac_verify"
        return {"reply": R.t("dac_ask", lang), "intent": "dac_code", "input_hint": "digits4", "quick_replies": []}

    def _dac_verify(self, conn, state, ents, lang):
        prof = self._profile(conn)
        phone_digits = "".join(ch for ch in str(prof.get("phone") or "") if ch.isdigit())
        consumer = str(prof.get("consumer_number") or "").upper()
        ok = (ents.get("digits4") and len(phone_digits) >= 4 and ents["digits4"] == phone_digits[-4:]) or \
             (ents.get("consumer_number") and ents["consumer_number"] == consumer)
        if ok:
            state.pop("awaiting", None)
            state["dac_attempts"] = 0
            state["verified_until"] = engine.fmt_dt(_now() + timedelta(minutes=VERIFIED_MINUTES))
            b = self._last_booking(conn)
            return self._dac_reveal(b, lang)
        state["dac_attempts"] = int(state.get("dac_attempts", 0)) + 1
        left = DAC_MAX_ATTEMPTS - state["dac_attempts"]
        if left <= 0:
            state.pop("awaiting", None)
            state["dac_attempts"] = 0
            state["dac_locked_until"] = engine.fmt_dt(_now() + timedelta(minutes=DAC_LOCK_MINUTES))
            return {"reply": R.t("dac_locked", lang), "intent": "dac_code"}
        state["awaiting"] = "dac_verify"
        return {"reply": R.t("dac_wrong", lang, left=left), "intent": "dac_code", "input_hint": "digits4",
                "quick_replies": []}

    def _dac_reveal(self, b, lang):
        if not b or b["tracking_step"] >= 5:
            return {"reply": R.t("dac_delivered", lang, booking_id=b["booking_id"] if b else "-"), "intent": "dac_code"}
        return {"reply": R.t("dac_ok", lang, booking_id=b["booking_id"], dac=b["delivery_otp"]),
                "intent": "dac_code", "sensitive": True}

    def _analytics(self, conn):
        return engine.build_analytics(conn)

    def _i_gas_left(self, conn, state, ents, lang):
        a = self._analytics(conn)
        return {
            "reply": R.t("gas_left", lang, kg=a["current_gas_kg"], pct=a["percentage_remaining"],
                         days=a["days_remaining"], likely=a["forecast_range"]["likely"],
                         range=a["forecast_range"]["label"], book_by=a["recommended_booking_date_formatted"]),
            "intent": "gas_left",
            "card": {"type": "gauge", "pct": a["percentage_remaining"], "kg": a["current_gas_kg"]},
        }

    def _i_next_booking(self, conn, state, ents, lang):
        a = self._analytics(conn)
        can, reason = self._eligibility(self._last_booking(conn), lang)
        key = "next_booking_ok" if can else "next_booking_locked"
        return {"reply": R.t(key, lang, book_by=a["recommended_booking_date_formatted"], reason=reason or ""),
                "intent": "next_booking"}

    def _i_book_refill(self, conn, state, ents, lang):
        can, reason = self._eligibility(self._last_booking(conn), lang)
        if not can:
            a = self._analytics(conn)
            return {"reply": R.t("next_booking_locked", lang, reason=reason, book_by=a["recommended_booking_date_formatted"]),
                    "intent": "book_refill"}
        prof = self._profile(conn)
        state["pending"] = {"type": "book_refill"}
        return self._confirm_card(R.t("book_confirm", lang, capacity=prof.get("cylinder_capacity") or 14.2,
                                      provider=prof.get("lpg_provider") or "Indane",
                                      price=f"{float(prof.get('current_refill_price') or 858):.0f}",
                                      payment="UPI / Cash on delivery"), lang, "book_refill")

    def _i_refill_history(self, conn, state, ents, lang):
        rows = [dict(r) for r in conn.execute("SELECT * FROM refill_history ORDER BY booking_date DESC").fetchall()]
        if not rows:
            return {"reply": R.t("no_booking", lang), "intent": "refill_history"}
        avg = sum(r["days_lasted"] for r in rows) / len(rows)
        spent = sum(r["amount_paid"] for r in rows)
        last = rows[0]
        return {"reply": R.t("history", lang, count=len(rows), avg_days=round(avg), spent=f"{spent:,.0f}",
                             last_date=_fmt_date(last["delivery_date"]), last_days=last["days_lasted"]),
                "intent": "refill_history"}

    def _i_add_guests(self, conn, state, ents, lang):
        people = ents.get("people")
        if not ents.get("start_date"):
            state["awaiting"] = "event_guests"
            state["awaiting_ctx"] = {"people": people}
            return {"reply": R.t("event_need_dates", lang), "intent": "add_guests"}
        return self._propose_event(state, "guests", ents, lang, people=people)

    def _i_family_away(self, conn, state, ents, lang):
        if not ents.get("start_date"):
            state["awaiting"] = "event_away"
            return {"reply": R.t("event_need_dates", lang), "intent": "family_away"}
        return self._propose_event(state, "away", ents, lang)

    def _propose_event(self, state, kind, ents, lang, people=None):
        start, end = ents["start_date"], ents["end_date"]
        if kind == "guests":
            people = people or 2
            state["pending"] = {"type": "event", "event_type": "guests", "start": start, "end": end, "people": people}
            reply = R.t("guests_confirm", lang, people=people, start=_fmt_date(start, "%d %b"), end=_fmt_date(end, "%d %b"))
        else:
            state["pending"] = {"type": "event", "event_type": "family_away", "start": start, "end": end}
            reply = R.t("away_confirm", lang, start=_fmt_date(start, "%d %b"), end=_fmt_date(end, "%d %b"))
        return self._confirm_card(reply, lang, f"add_{kind}")

    def _i_checkin(self, conn, state, ents, lang):
        low = normalize(self._last_text(state))
        level = self._checkin_level(low)
        today = day = date.today()
        if set(low.split()) & {"yesterday", "kal", "कल", "ninne", "nethu", "ನಿನ್ನೆ", "நேற்று", "నిన్న"}:
            day = today - timedelta(days=1)     # "kal" with cooking always means yesterday
        elif ents.get("start_date") and timedelta(0) <= today - date.fromisoformat(ents["start_date"]) <= timedelta(days=6):
            day = date.fromisoformat(ents["start_date"])
        state["pending"] = {"type": "checkin", "level": level, "date": day.isoformat()}
        label = R.T["checkin_levels"][level][lang]
        return self._confirm_card(R.t("checkin_confirm" if day == today else "checkin_confirm_past", lang, level=label,
                                      day=_fmt_date(day.isoformat(), "%d %b")), lang, "checkin")

    def _i_ran_out(self, conn, state, ents, lang):
        state["pending"] = {"type": "ran_out"}
        return self._confirm_card(R.t("ranout_confirm", lang), lang, "ran_out")

    def _i_test_code(self, conn, state, ents, lang):
        if ents.get("test_code"):
            return self._test_code(ents["test_code"], lang)
        state["awaiting"] = "test_code"
        return {"reply": R.t("test_code_ask", lang), "intent": "test_code", "quick_replies": []}

    def _i_weight_check(self, conn, state, ents, lang):
        nums = ents.get("numbers", [])
        if nums:
            return self._weight(conn, nums, lang)
        state["awaiting"] = "weight"
        return {"reply": R.t("weight_ask", lang), "intent": "weight_check", "quick_replies": []}

    def _i_nearest_agency(self, conn, state, ents, lang):
        from backend import locator
        prof = self._profile(conn)
        brand = locator.detect_brand(self._last_text(state))
        ui = {"open": "locator", "brand": "all" if brand == "other" else brand}
        if brand != "other":
            home = locator.info()["default_home"]
            near = locator.nearby(home["lat"], home["lon"], 5, brand=brand, use_osm=False)["agencies"][:4]
            if near:
                lines = "\n".join(f"• {a['name']} ({a['distance_km']} km)" for a in near)
                return {"reply": R.t("brand_agencies", lang, area=home["label"], lines=lines),
                        "intent": "nearest_agency", "ui": ui}
        return {"reply": R.t("nearest_agency", lang, distributor=prof.get("distributor_name") or "-"),
                "intent": "nearest_agency", "ui": ui}

    def _i_official_channels(self, conn, state, ents, lang):
        from backend import locator
        prof = self._profile(conn)
        asked = locator.detect_brand(self._last_text(state))
        ch = locator.channels_for(self._last_text(state) if asked != "other" else (prof.get("lpg_provider") or ""))
        lines = "; ".join(f"{c['label']}: {c['value']}" for c in ch["channels"])
        return {"reply": R.t("official_channels", lang, provider=ch["name"], lines=lines),
                "intent": "official_channels", "ui": {"open": "locator"}}

    def _i_price(self, conn, state, ents, lang):
        a = self._analytics(conn)
        prof = self._profile(conn)
        return {"reply": R.t("price", lang, price=f"{float(prof.get('current_refill_price') or 858):.0f}",
                             capacity=prof.get("cylinder_capacity") or 14.2,
                             daily=f"{a['daily_cost_inr']:.0f}", monthly=f"{a['monthly_cost_inr']:.0f}"),
                "intent": "price"}

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _last_text(state):
        return state.get("_last_text", "")

    @staticmethod
    def _checkin_level(low):
        none_w = ("didn't cook", "didnt cook", "did not cook", "no cooking", "not cook", "nahi bana", "nahi banaya",
                  "नहीं बना", "नहीं बनाया", "maadilla", "ಮಾಡಿಲ್ಲ", "samaikkala", "சமைக்கவில்லை", "சமைக்கல",
                  "cheyaledu", "చేయలేదు", "ordered food", "ate out", "bahar khaya")
        less_w = ("less", "kam", "कम", "kadime", "ಕಡಿಮೆ", "kammi", "குறைவ", "konchem", "తక్కువ", "thakkuva", "little")
        more_w = ("more", "zyada", "jyada", "ज़्यादा", "ज्यादा", "jaasti", "ಹೆಚ್ಚು", "adhigam", "அதிக", "ekkuva", "ఎక్కువ", "lot")
        if any(w in low for w in none_w):
            return "none"
        if any(w in low for w in less_w):
            return "less"
        if any(w in low for w in more_w):
            return "more"
        return "normal"

    def _test_code(self, code, lang):
        try:
            res = safety.decode_test_code(code)
        except ValueError:
            return {"reply": R.t("test_code_ask", lang), "intent": "test_code"}
        period = f"{R.QUARTER_NAMES[res['letter']][lang]} {res['year']}"
        key = {"ok": "test_code_ok", "soon": "test_code_soon", "overdue": "test_code_overdue"}[res["status"]]
        out = {"reply": R.t(key, lang, code=res["code"], period=period), "intent": "test_code", "card": {"type": "test_code", **res}}
        if res["status"] == "overdue":
            out["warning"] = True
        return out

    def _weight(self, conn, nums, lang):
        cyl = conn.execute("SELECT tare_weight FROM cylinder_status ORDER BY id DESC LIMIT 1").fetchone()
        prof = self._profile(conn)
        expected = float(prof.get("cylinder_capacity") or 14.2)
        nums = [n for n in nums if 1 <= n <= 80]
        if len(nums) >= 2:
            tare, gross = sorted(nums[:2])
        elif len(nums) == 1 and cyl:
            tare, gross = float(cyl["tare_weight"]), nums[0]
        else:
            return {"reply": R.t("weight_ask", lang), "intent": "weight_check"}
        try:
            res = safety.weight_check(gross, tare, expected)
        except ValueError:
            return {"reply": R.t("weight_bad_input", lang), "intent": "weight_check"}
        if res["within_tolerance"]:
            reply = R.t("weight_ok", lang, net=res["net_kg"], expected=res["expected_kg"])
        else:
            reply = R.t("weight_short", lang, net=res["net_kg"], expected=res["expected_kg"], short=res["short_g"])
        return {"reply": reply, "intent": "weight_check", "card": {"type": "weight", **res},
                "warning": not res["within_tolerance"]}

    # ------------------------------------------------------------ actions (after confirm)
    def _execute(self, conn, pending, lang, state):
        kind = pending.get("type")
        try:
            if kind in ("remove_events", "end_events"):
                done = 0
                for i in pending["ids"]:
                    if kind == "remove_events":
                        done += conn.execute("DELETE FROM usage_events WHERE id = ?", (i,)).rowcount
                    else:
                        done += conn.execute("UPDATE usage_events SET end_date = ? WHERE id = ?", (pending["end"], i)).rowcount
                conn.commit()
                a = self._analytics(conn)
                key = "events_none" if not done else "remove_done" if kind == "remove_events" else "end_done"
                return {"reply": R.t(key, lang, likely=a["forecast_range"]["likely"]),
                        "intent": "remove_event", "refresh": ["cylinder", "calendar"]}
            if kind == "remove_checkin":
                conn.execute("DELETE FROM daily_checkins WHERE checkin_date = ?", (pending["date"],))
                conn.commit()
                a = self._analytics(conn)
                return {"reply": R.t("remove_done", lang, likely=a["forecast_range"]["likely"]),
                        "intent": "remove_checkin", "refresh": ["cylinder", "calendar"]}
            if kind == "book_refill":
                payload, code = self.place_booking(conn, {})
                if code != 200:
                    return {"reply": R.t("action_failed", lang, reason=payload.get("error", "")), "intent": "book_refill"}
                b = payload["booking"]
                return {"reply": R.t("book_done", lang, booking_id=b["booking_id"], eta=_fmt_date(b["estimated_delivery_date"])),
                        "intent": "book_refill", "refresh": ["booking", "alerts"]}
            if kind == "event":
                etype = pending["event_type"]
                title = engine.EVENT_TYPES[etype]["label"] + " (via assistant)"
                cur = conn.execute('''
                INSERT INTO usage_events (event_type, title, start_date, end_date, people_delta, multiplier, note)
                VALUES (?, ?, ?, ?, ?, NULL, 'Added from chat')
                ''', (etype, title, pending["start"], pending["end"], pending.get("people")))
                state["last_event_id"] = cur.lastrowid
                conn.commit()
                a = self._analytics(conn)
                return {"reply": R.t("event_done", lang, likely=a["forecast_range"]["likely"]),
                        "intent": "event", "refresh": ["cylinder", "calendar"]}
            if kind == "checkin":
                conn.execute('''
                INSERT INTO daily_checkins (checkin_date, level) VALUES (?, ?)
                ON CONFLICT(checkin_date) DO UPDATE SET level = excluded.level
                ''', (pending["date"], pending["level"]))
                conn.commit()
                a = self._analytics(conn)
                return {"reply": R.t("checkin_done", lang, level=R.T["checkin_levels"][pending["level"]][lang],
                                     kg=a["current_gas_kg"]), "intent": "checkin", "refresh": ["cylinder", "calendar"]}
            if kind == "ran_out":
                cycle = engine.close_cylinder_cycle(conn, "ran_out", calibrate=True)
                if cycle is None:
                    return {"reply": R.t("action_failed", lang, reason="no active cylinder"), "intent": "ran_out"}
                self.install_cylinder(conn)
                conn.execute("INSERT INTO alerts (title, message, alert_type, is_read) VALUES ('Cylinder Cycle Recorded', ?, 'success', 0)",
                             (f"Cylinder lasted {cycle['days_lasted']} days ({cycle['avg_daily_kg']} kg/day). Recorded from chat.",))
                conn.commit()
                return {"reply": R.t("ranout_done", lang, days=cycle["days_lasted"], rate=cycle["avg_daily_kg"]),
                        "intent": "ran_out", "refresh": ["cylinder", "calendar", "alerts"]}
        except Exception as e:  # keep the chat alive; report plainly
            return {"reply": R.t("action_failed", lang, reason=str(e)), "intent": kind}
        return {"reply": R.t("fallback", lang), "intent": "fallback"}
