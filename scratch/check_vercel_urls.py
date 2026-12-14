import urllib.request
import re

urls = [
    'https://smartlpg.vercel.app',
    'https://smart-lpg.vercel.app'
]

for url in urls:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        res = urllib.request.urlopen(req, timeout=10)
        content = res.read().decode('utf-8', errors='ignore')
        m = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE)
        title = m.group(1) if m else "None"
        print(f"URL: {url}")
        print(f"  Title: {title}")
        print(f"  Contains SmartLPG: {'SmartLPG' in content}")
        print(f"  Contains app.js: {'app.js' in content}")
        print(f"  Length: {len(content)}")
    except Exception as e:
        print(f"URL {url} failed: {e}")
