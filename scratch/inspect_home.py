import urllib.request, ssl, re
ctx = ssl._create_unverified_context()

req = urllib.request.Request('https://smartlpg.vercel.app/', headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=10, context=ctx) as res:
    html = res.read().decode('utf-8')
    scripts = re.findall(r'<script[^>]*src=[\'"]([^\'"]+)[\'"]', html)
    links = re.findall(r'<link[^>]*href=[\'"]([^\'"]+)[\'"]', html)
    print('Scripts:', scripts)
    print('Stylesheets:', links[:5])
    # Check for any unique strings
    print('Has btnAdvDelivery:', 'btnAdvDelivery' in html)
    print('Has theme toggle:', 'themeToggle' in html)
    print('Length:', len(html))
