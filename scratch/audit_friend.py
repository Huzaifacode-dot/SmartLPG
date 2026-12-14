import re

with open('scratch/friend_index.html', encoding='utf-8') as f:
    html = f.read()
with open('scratch/friend_app.js', encoding='utf-8') as f:
    js = f.read()
with open('scratch/friend_style.css', encoding='utf-8') as f:
    css = f.read()

# 1. Check all onclick attributes in HTML
onclicks = re.findall(r'onclick=["\']([^"\']+)["\']', html)
print('HTML onclick handlers:', onclicks)

# Extract function names called in onclick
for oc in onclicks:
    fn = oc.split('(')[0].strip()
    if fn == 'window.print':
        continue
    defined = f'function {fn}(' in js or f'window.{fn}' in js
    print(f'  onclick fn {fn}: defined in JS = {defined}')

# 2. Check all getElementById in JS and whether ID exists in HTML
html_ids = set(re.findall(r'id=["\']([^"\']+)["\']', html))
js_get_ids = sorted(set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', js)))
missing_in_html = [i for i in js_get_ids if i not in html_ids]
print('\nJS getElementById missing in HTML:', missing_in_html)

# 3. Check querySelector / querySelectorAll targets in JS
qs = re.findall(r'querySelector(?:All)?\(["\']([^"\']+)["\']\)', js)
print('\nJS querySelectors:', sorted(set(qs)))

# 4. Check all fetch URLs in JS vs Flask routes
fetch_urls = sorted(set(re.findall(r'fetch\([\'"`]([^\'"`]+)[\'"`]', js)))
print('\nJS fetch URLs:', fetch_urls)

# 5. Check CSS pseudo-elements and pointer-events
pseudos = re.findall(r'([^{]+\:\:(?:before|after)\s*\{[^}]+\})', css)
print(f'\nCSS ::before/::after blocks: {len(pseudos)}')
for p in pseudos:
    if 'pointer-events' not in p and ('inset' in p or 'width: 100%' in p or 'height: 100%' in p or 'position: absolute' in p):
        print('  Potential pseudo overlay without pointer-events:none ->', p.splitlines()[0].strip())
