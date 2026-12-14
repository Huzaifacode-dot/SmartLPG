import urllib.request

url = 'https://smartlpg.vercel.app/api/profile'
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as res:
        print("Status:", res.status)
        print("Headers:", res.headers.items())
        print("Body:", res.read()[:500].decode("utf-8", errors="ignore"))
except Exception as e:
    print("Error:", e)
