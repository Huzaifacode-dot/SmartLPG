import urllib.request
import json

def check_deployment():
    base = "https://smartlpg.vercel.app"
    
    # 1. Check JS file
    print("Checking static JS...")
    for js_path in ["/static/js/app.js", "/js/app.js"]:
        try:
            req = urllib.request.Request(f"{base}{js_path}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as res:
                js_content = res.read().decode("utf-8")
                has_fix = "parseInt(rawMealVal" in js_content or "mealMins" in js_content
                print(f"  {js_path}: status={res.status}, has_fix={has_fix}, len={len(js_content)}")
        except Exception as e:
            print(f"  {js_path} error: {e}")

    # 2. Check API: details update
    print("\nChecking API /api/profile/details-update...")
    payload = json.dumps({
        "household_size": 4,
        "adults": 2,
        "children": 2,
        "classification": "Family Household",
        "meals_per_day": 3,
        "cooking_days_per_week": 7,
        "avg_time_meal": 20,
        "flame_intensity": "Medium Flame",
        "frequently_cooked": ["Rice", "Soup", "Stew", "Water & Egg Boiling"],
        "extra_activities": [],
        "weekly_extra_hours": 0,
        "cylinder_capacity_kg": 14.2,
        "cylinder_cost": 850,
        "efficiency_habits": {
            "pressure_cooker": False,
            "energy_saving_lids": True,
            "batch_cooking": True,
            "reheat_on_stove": False
        }
    }).encode("utf-8")

    try:
        req = urllib.request.Request(
            f"{base}/api/profile/details-update",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0"
            }
        )
        with urllib.request.urlopen(req, timeout=15) as res:
            res_data = json.loads(res.read().decode("utf-8"))
            print(f"  Status: {res.status}")
            print(f"  Response success: {res_data.get('success')}")
            print(f"  Days remaining: {res_data.get('days_remaining')}")
    except Exception as e:
        print(f"  API details-update error: {e}")

    # 3. Check Advance delivery step
    print("\nChecking API /api/booking/advance-step...")
    try:
        req = urllib.request.Request(
            f"{base}/api/booking/advance-step/LPG-IND-2026-3637",
            data=b"{}",
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0"
            }
        )
        with urllib.request.urlopen(req, timeout=15) as res:
            res_data = json.loads(res.read().decode("utf-8"))
            print(f"  Status: {res.status}")
            print(f"  Response success: {res_data.get('success')}")
            print(f"  Current step: {res_data.get('current_step')}")
            print(f"  Status label: {res_data.get('status')}")
    except Exception as e:
        print(f"  API advance-step error: {e}")

if __name__ == "__main__":
    check_deployment()
