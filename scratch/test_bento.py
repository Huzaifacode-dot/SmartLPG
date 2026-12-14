import os, sys, re

sys.path.insert(0, os.path.abspath('.'))

from backend.app import app

client = app.test_client()

# 1. Test GET /
res = client.get('/')
assert res.status_code == 200, f'GET / returned {res.status_code}'
html = res.data.decode('utf-8')
print('GET / Status: 200 OK')

# Check Bento Grid elements
assert 'bento-grid' in html, 'Missing bento-grid'
assert 'bento-tile-hero' in html, 'Missing hero tile'
assert 'bento-tile-dark' in html, 'Missing dark tile'
assert 'bento-tile-accent' in html, 'Missing accent tile'
assert 'bentoSimSlider' in html, 'Missing interactive demo slider'
assert 'geist' in html.lower(), 'Missing Geist font'
assert 'lucide' in html.lower(), 'Missing Lucide icons'

# Check 0 emojis
emoji_matches = set(re.findall(r'[\u2600-\u27bf\U00010000-\U0010ffff]', html))
print('Emojis in rendered HTML:', emoji_matches)
assert len(emoji_matches) == 0, f'Found emojis: {emoji_matches}'

# Check all 10 bento tiles exist
for i in range(1, 11):
    assert f'id="bentoTile{i}"' in html, f'Missing bentoTile{i}'
print('All 10 Bento tiles verified!')

# 2. Test GET /api/cylinder/current
res_cyl = client.get('/api/cylinder/current')
assert res_cyl.status_code == 200
print('GET /api/cylinder/current: 200 OK')

# 3. Test GET /api/profile
res_prof = client.get('/api/profile')
assert res_prof.status_code == 200
print('GET /api/profile: 200 OK')

# 4. Test static assets
with open('frontend/static/css/style.css', 'r', encoding='utf-8') as f:
    css = f.read()
assert 'bento-grid' in css
assert 'bentoAppear' in css
assert 'prefers-reduced-motion' in css
assert '@media (max-width: 860px)' in css
print('All CSS Bento tokens verified!')

print('ALL TESTS PASSED PERFECTLY!')
