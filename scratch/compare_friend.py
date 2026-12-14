import subprocess, re

w_html = subprocess.check_output(['git', 'show', '6af62ab:frontend/templates/index.html']).decode('utf-8')
f_html = subprocess.check_output(['git', 'show', 'origin/main:frontend/templates/index.html']).decode('utf-8')
w_js   = subprocess.check_output(['git', 'show', '6af62ab:frontend/static/js/app.js']).decode('utf-8')
f_js   = subprocess.check_output(['git', 'show', 'origin/main:frontend/static/js/app.js']).decode('utf-8')

w_ids = set(re.findall(r'id=["\']([^"\']+)["\']', w_html))
f_ids = set(re.findall(r'id=["\']([^"\']+)["\']', f_html))
js_ids = set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', f_js))

print('Missing IDs in friend HTML vs 6af62ab:', sorted(w_ids - f_ids))
print('New IDs in friend HTML vs 6af62ab:', sorted(f_ids - w_ids))
print('IDs in friend app.js missing in friend HTML:', sorted(js_ids - f_ids))

# Also check if friend's HTML or CSS has syntax errors or missing classes or JS issues
print('w_js length:', len(w_js), 'f_js length:', len(f_js))
