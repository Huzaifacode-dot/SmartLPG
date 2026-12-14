import urllib.request
import urllib.error

url = 'https://smartlpg.vercel.app/api/profile/details-update'
for m in ['GET', 'POST', 'OPTIONS']:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}, method=m)
        if m == 'POST':
            req.data = b'{}'
            req.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(req, timeout=10) as res:
            print(f'{m}: {res.status}, allow={res.headers.get("allow")}')
    except urllib.error.HTTPError as e:
        print(f'{m}: {e.code}, allow={e.headers.get("allow")}, body={e.read()[:200]}')
    except Exception as e:
        print(f'{m}: {e}')
