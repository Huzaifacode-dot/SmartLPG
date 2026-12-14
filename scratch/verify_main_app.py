import os, sys, re, shutil

sys.path.insert(0, os.path.abspath('.'))

# 1. Sync public assets
sync_pairs = [
    ('frontend/static/css/style.css', 'public/css/style.css'),
    ('frontend/static/css/style.css', 'public/static/css/style.css'),
    ('frontend/static/js/app.js', 'public/js/app.js'),
    ('frontend/static/js/app.js', 'public/static/js/app.js'),
    ('frontend/static/images/logo.png', 'public/images/logo.png'),
    ('frontend/static/images/logo.png', 'public/static/images/logo.png'),
]
for src, dst in sync_pairs:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
print('Public static assets synced cleanly.')

# 2. Verify HTML/JS ID parity
with open('frontend/templates/index.html', encoding='utf-8') as f:
    html = f.read()
with open('frontend/static/js/app.js', encoding='utf-8') as f:
    js = f.read()

html_ids = set(re.findall(r'id=["\']([^"\']+)["\']', html))
js_ids = set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', js))
missing_ids = sorted(js_ids - html_ids)
print('Missing IDs in HTML:', missing_ids)
assert len(missing_ids) == 0, f'Missing IDs found: {missing_ids}'

# 3. Verify backend & Flask test client end-to-end
from backend.app import app
client = app.test_client()

assert client.get('/').status_code == 200
assert client.get('/static/css/style.css').status_code == 200
assert client.get('/static/js/app.js').status_code == 200
assert client.get('/static/images/logo.png').status_code == 200

assert client.get('/api/profile').status_code == 200
assert client.get('/api/cylinder/current').status_code == 200
assert client.get('/api/refills').status_code == 200
assert client.get('/api/alerts').status_code == 200
assert client.get('/api/auth/current').status_code == 200

# What-If prediction test
r_wif = client.post('/api/predict/what-if', json={
    'family_size': 5, 'meals_per_day': 3, 'cooking_hours': 3.2,
    'cylinder_capacity': 14.2, 'flame_intensity': 'High', 'efficiency_mode': False
})
assert r_wif.status_code == 200 and 'predicted_burn_rate_kg' in r_wif.get_json()

# Details wizard save test
r_det = client.post('/api/profile/details-update', json={
    'cylinder_capacity': 14.2, 'date_of_last_refill': '2026-10-12',
    'current_refill_price': 858.0, 'household_classification': 'Family Household',
    'adults_count': 2, 'children_count': 2, 'family_size': 4,
    'cooking_meals_per_day': 3, 'cooking_days_per_week': 7, 'avg_time_per_meal': 20,
    'daily_cooking_hours': 1.0, 'flame_intensity': 'Medium Flame',
    'frequently_cooked_foods': ['Rice', 'Soup', 'Stew', 'Water & Egg Boiling'],
    'extra_appliances': [], 'extra_weekly_hours': 0,
    'use_pressure_cooker': True, 'use_saving_lids': True,
    'cook_in_batches': True, 'reheat_on_stove': False
})
assert r_det.status_code == 200 and r_det.get_json().get('status') == 'success'

# Tracking advance & reset test
assert client.post('/api/booking/reset-demo').status_code == 200
b = client.get('/api/booking/active').get_json()
bid = b['booking_id']
assert b['tracking_step'] == 1
for expected_step in [2, 3, 4, 5]:
    adv = client.post(f'/api/booking/advance-step/{bid}').get_json()
    assert adv['step'] == expected_step, f"Expected {expected_step}, got {adv}"
# Wrap around at step 5 -> 1
adv_wrap = client.post(f'/api/booking/advance-step/{bid}').get_json()
assert adv_wrap['step'] == 1 and adv_wrap.get('reset') is True

# Restore default Step 1 demo state + login check
assert client.post('/api/booking/reset-demo').status_code == 200
r_auth = client.post('/api/auth/login', json={'identifier': 'IND-7492810', 'password': 'smartlpg123'})
assert r_auth.status_code == 200 and r_auth.get_json().get('status') == 'success'

print('ALL END-TO-END VERIFICATION CHECKS PASSED!')
