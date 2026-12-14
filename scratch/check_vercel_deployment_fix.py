import urllib.request, json, ssl
ctx = ssl._create_unverified_context()

# Check latest status on smartlpg
for base_url in ["https://smartlpg.vercel.app", "https://smartlpg-git-main-mohammedhuzaifa390-2007s-projects.vercel.app"]:
    try:
        req = urllib.request.Request(f"{base_url}/static/js/app.js", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10, context=ctx) as res:
            content = res.read().decode('utf-8')
            has_fix = "parseInt(rawMealVal" in content or "syncWizardStateFromInputs" in content
            print(f"{base_url}/static/js/app.js: status={res.status}, len={len(content)}, has_fix={has_fix}")
    except Exception as e:
        print(f"{base_url} error: {e}")
