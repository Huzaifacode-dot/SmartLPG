"""
Cylinder safety helpers shared by the chatbot and the /api/safety endpoints.

Test-due code: painted on one of the three stay plates around the cylinder neck,
letter = quarter (A Jan-Mar, B Apr-Jun, C Jul-Sep, D Oct-Dec), two digits = year.

Weight check: net gas = scale reading - tare weight stamped on the cylinder.
The commonly cited tolerance for a 14.2 kg domestic cylinder is 150 g; some
sources cite other figures, so it is configurable.
"""
import re
from calendar import monthrange
from datetime import date

QUARTER_START = {"A": 1, "B": 4, "C": 7, "D": 10}
DEFAULT_TOLERANCE_KG = 0.150
SOON_DAYS = 90


def decode_test_code(code, today=None):
    today = today or date.today()
    m = re.fullmatch(r"\s*([A-Da-d])\s*[-/ ]?\s*(\d{2})\s*", str(code or ""))
    if not m:
        raise ValueError("Enter a code like B-27: a letter A-D followed by a two-digit year.")
    letter, yy = m.group(1).upper(), int(m.group(2))
    year = 2000 + yy
    start_month = QUARTER_START[letter]
    due_start = date(year, start_month, 1)
    end_month = start_month + 2
    due_end = date(year, end_month, monthrange(year, end_month)[1])
    if today > due_end:
        status = "overdue"
    elif (due_start - today).days <= SOON_DAYS:
        status = "soon"
    else:
        status = "ok"
    # A code more than 10 years ahead is almost certainly a misread
    plausible = year <= today.year + 10
    return {
        "code": f"{letter}-{yy:02d}",
        "letter": letter,
        "year": year,
        "due_start": due_start.isoformat(),
        "due_end": due_end.isoformat(),
        "status": status,
        "plausible": plausible,
        "days_until_due": (due_start - today).days,
    }


def weight_check(gross_kg, tare_kg, expected_net_kg=14.2, tolerance_kg=DEFAULT_TOLERANCE_KG):
    try:
        gross, tare, expected = float(gross_kg), float(tare_kg), float(expected_net_kg)
        tol = float(tolerance_kg)
    except (TypeError, ValueError):
        raise ValueError("Scale reading, tare weight and expected net weight must be numbers.")
    if not (3 <= tare <= 40) or gross <= tare or gross > tare + expected + 3:
        raise ValueError("The scale reading should be more than the tare weight, and the numbers must be in kg.")
    net = gross - tare
    short_kg = max(0.0, expected - net)
    return {
        "gross_kg": round(gross, 2),
        "tare_kg": round(tare, 2),
        "net_kg": round(net, 2),
        "expected_kg": round(expected, 2),
        "short_g": int(round(short_kg * 1000)),
        "tolerance_g": int(round(tol * 1000)),
        "within_tolerance": short_kg <= tol + 1e-9,
    }
