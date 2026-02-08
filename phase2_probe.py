"""
Phase 2: Access Acquisition - Detailed Probe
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

print('[1] Offers list:')
r = requests.get(f'{BASE}/offercenterapi/v3/offers?page=0&perpage=20', headers=h())
if r.status_code == 200:
    offers = r.json()
    if isinstance(offers, list):
        for o in offers[:10]:
            oid = o.get('id', '?')
            status = o.get('status', '?')
            name = str(o.get('name', '?'))[:40]
            print(f'  ID:{oid} Status:{status} Name:{name}')
print()

print('[2] Roles available:')
r = requests.get(f'{BASE}/systemcenterapi/v1/roles?page=0&perpage=50', headers=h())
if r.status_code == 200:
    data = r.json()
    items = data.get('items', data) if isinstance(data, dict) else data
    if isinstance(items, list):
        for role in items:
            if isinstance(role, dict):
                rid = role.get('id', '?')
                rname = role.get('name', '?')
                pred = role.get('isPredefined', '?')
                print(f'  {rid}: {rname} (predefined:{pred})')
print()

print('[3] User permissions:')
r = requests.get(f'{BASE}/systemcenterapi/v1/users/9153', headers=h())
if r.status_code == 200:
    print(r.text[:500])
print()

print('[4] Widget/Webshop config:')
for ep in ['/widgetapi/v1/configuration', '/webshopapi/v1/configuration']:
    r = requests.get(f'{BASE}{ep}', headers=h())
    print(f'  {ep}: {r.status_code}')
print()

print('[5] Capacity API:')
for ep in ['/capacitycenterapi/v1/capacity', '/capacitycenterapi/v1/timeslots']:
    r = requests.get(f'{BASE}{ep}', headers=h())
    print(f'  {ep}: {r.status_code}')
print()

print('[6] Scanning API (eLoxx related):')
for ep in ['/scanningapi/v1/accesszones', '/scanningapi/v1/devices']:
    r = requests.get(f'{BASE}{ep}', headers=h())
    print(f'  {ep}: {r.status_code}')
    if r.status_code == 200:
        print(f'    {r.text[:150]}')
