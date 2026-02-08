"""
Phase 2: Access Acquisition
Goal: Find a way to create basket/order/ticket/resale
"""
import requests
import json

JWT = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IkRNaEdmT2NPVDQ3ZUN3ekNOWHZLdGxHa3Q2OEIzTzBRIn0.eyJhdWQiOiJiZDQyNzlkYS03ZWE1LTQ3ZDAtODFlZS04M2U5NzI5YmQ5MTEiLCJleHAiOjE3NzA1ODIzNTgsImlhdCI6MTc3MDU3ODc1OCwiaXNzIjoibG9naW4uc3RhZ2luZy1lbnZpc28uaW8iLCJzdWIiOiI4ODU1Y2U0NS1iNzY0LTRhNDctOGQyYy1lNWIxYjIwZDViMWIiLCJqdGkiOiJmZGJiMDUwNC1iZmNhLTQ0OGUtOWQyYi1iMjU1MTBlY2YxZDciLCJhdXRoZW50aWNhdGlvblR5cGUiOiJSRUZSRVNIX1RPS0VOIiwidHR5IjoiYXQiLCJlbWFpbCI6ImdhdWNoaWl5QGludGlncml0aS5tZSIsImVtYWlsX3ZlcmlmaWVkIjp0cnVlLCJwcmVmZXJyZWRfdXNlcm5hbWUiOiJnYXVjaGlpeUBpbnRpZ3JpdGkubWUiLCJyb2xlcyI6WyJkZWZhdWx0IHVzZXIgcm9sZSJdLCJhdXRoX3RpbWUiOjE3NzA1NzU5NjgsInNjb3BlIjoib3BlbmlkIG9mZmxpbmVfYWNjZXNzIiwiYXBwbGljYXRpb25JZCI6ImJkNDI3OWRhLTdlYTUtNDdkMC04MWVlLTgzZTk3MjliZDkxMSIsInRpZCI6IjRkZmIyMmQ2LTVhYzMtNDg5Mi1iZmYyLTZhZjY2NjA4ZmRlOCIsInNpZCI6IjZkMGIxNGY5LTI3MzktNGFmMC05MmJmLWE0ZDY1NzAyNDYwOSIsImxhc3ROYW1lIjoiVEVTVCIsImN1c3RvbTp0d29mYWN0b3IiOmZhbHNlLCJjdXN0b206c3NvX3RlbmFudGlkIjowLCJjdXN0b206dXNlcmlkIjoiOTE1MyIsImN1c3RvbTpsYW5ndWFnZSI6ImVuIiwiY3VzdG9tOmlkZW50aXR5cHJvdmlkZXJpZCI6MCwiZmlyc3ROYW1lIjoiR0FVQ0hJSVkiLCJjdXN0b206dGVuYW50aWQiOiIyNDU5IiwibmFtZSI6IkdBVUNISUlZIFRFU1QiLCJjdXN0b206cGVybWlzc2lvbnMiOiJcdTAwMDEiLCJndHkiOlsiYXV0aG9yaXphdGlvbl9jb2RlIiwicmVmcmVzaF90b2tlbiJdfQ.8FtyTPP7d9yY1pNSQAoX-MAovdzKcDGbArKJBD8SKAA'
KEY = '0L9t62StCEGkIW5mOu8JvQ=='
BASE = 'https://api.staging-enviso.io'

def h(): 
    return {
        'Authorization': f'Bearer {JWT}', 
        'x-tenantsecretkey': KEY, 
        'Content-Type': 'application/json'
    }

print('=' * 70)
print('PHASE 2: ACCESS ACQUISITION')
print('=' * 70)
print()

# 1. Current user profile and roles
print('[1] Current user profile:')
r = requests.get(f'{BASE}/systemcenterapi/v1/profiles', headers=h())
if r.status_code == 200:
    d = r.json()
    print(json.dumps(d, indent=2)[:600])
print()

# 2. Available roles
print('[2] Available roles:')
r = requests.get(f'{BASE}/systemcenterapi/v1/roles?page=0&perpage=100', headers=h())
print(f'Status: {r.status_code}')
if r.status_code == 200:
    print(r.text[:500])
print()

# 3. Tenant info
print('[3] Tenant 2459 info:')
r = requests.get(f'{BASE}/systemcenterapi/v1/tenants/2459', headers=h())
print(f'Status: {r.status_code}')
if r.status_code == 200:
    print(r.text[:500])
print()

# 4. Direct selling
print('[4] Direct selling endpoints:')
for ep in ['/directsellingapi/v4/baskets', '/directsellingapi/v4/salespoints', '/directsellingapi/v4/offers']:
    r = requests.get(f'{BASE}{ep}', headers=h())
    print(f'  {ep.split("/")[-1]}: {r.status_code}')
print()

# 5. Offers list
print('[5] Offers available:')
r = requests.get(f'{BASE}/offercenterapi/v3/offers?page=0&perpage=10', headers=h())
print(f'Status: {r.status_code}')
if r.status_code == 200:
    data = r.json()
    items = data.get('items', [])
    print(f'Found {len(items)} offers')
    for item in items[:5]:
        oid = item.get('id', '?')
        name = item.get('name', '?')
        status = item.get('status', '?')
        print(f'  ID:{oid} Status:{status} Name:{name[:30]}')
print()

# 6. Shop/widget endpoints (public facing)
print('[6] Public shop endpoints:')
for ep in ['/shopapi/v1/widget', '/webshopapi/v1/offers', '/widgetapi/v1/offers']:
    r = requests.get(f'{BASE}{ep}', headers=h())
    print(f'  {ep}: {r.status_code}')
print()

# 7. Reseller venues (to find partners with enabled booking)
print('[7] Reseller venues (partners with booking):')
r = requests.get(f'{BASE}/resellercenterapi/v1/venues?page=0&perpage=50', headers=h())
print(f'Status: {r.status_code}')
if r.status_code == 200:
    data = r.json()
    items = data.get('items', data) if isinstance(data, dict) else data
    if isinstance(items, list):
        print(f'Found {len(items)} venues')
        for v in items[:3]:
            print(f'  {v}')
