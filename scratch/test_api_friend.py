import os, sys, json
sys.path.insert(0, os.path.abspath('.'))
from backend.app import app

client = app.test_client()

r1 = client.get('/api/profile')
print('GET /api/profile:', r1.status_code, 'keys:', len(r1.get_json() or {}))

r2 = client.post('/api/profile/details-update', json={
    'cylinder_capacity': 14.2,
    'date_of_last_refill': '2026-11-22',
    'current_refill_price': 858.0,
    'household_classification': 'Family Household',
    'adults_count': 2,
    'children_count': 2,
    'family_size': 4,
    'cooking_meals_per_day': 3,
    'cooking_days_per_week': 7,
    'avg_time_per_meal': 20,
    'daily_cooking_hours': 1.0,
    'flame_intensity': 'Medium Flame',
    'frequently_cooked_foods': ['Rice', 'Soup'],
    'extra_appliances': [],
    'extra_weekly_hours': 0,
    'use_pressure_cooker': True,
    'use_saving_lids': True,
    'cook_in_batches': True,
    'reheat_on_stove': False
})
print('POST /api/profile/details-update:', r2.status_code, r2.get_json())

r3 = client.get('/api/booking/active')
b = r3.get_json()
print('GET /api/booking/active:', r3.status_code, 'booking_id:', b.get('booking_id'), 'step:', b.get('tracking_step'))
if b.get('booking_id'):
    bid = b['booking_id']
    r4 = client.post(f'/api/booking/advance-step/{bid}')
    print('POST /api/booking/advance-step:', r4.status_code, r4.get_json())
    r5 = client.post('/api/booking/reset-demo')
    print('POST /api/booking/reset-demo:', r5.status_code, r5.get_json())
