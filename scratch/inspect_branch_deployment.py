import urllib.request, ssl
ctx = ssl._create_unverified_context()

base = "https://smartlpg-git-main-mohammedhuzaifa390-2007s-projects.vercel.app"

for path in ["/", "/static/js/app.js", "/static/css/style.css", "/api/profile"]:
    try:
        req = urllib.request.Request(f"{base}{path}", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10, context=ctx) as res:
            data = res.read()
            print(f"{path}: status={res.status}, type={res.headers.get('Content-Type')}, len={len(data)}")
            if path == "/static/js/app.js":
                print("  Sample:", data[:150])
    except Exception as e:
        print(f"{path} error: {e}")
