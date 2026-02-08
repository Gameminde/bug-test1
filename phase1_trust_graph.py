"""
Phase 1: Trust Graph (TG-1)
Goal: Identify which services trust JWT vs tenant secret vs API key
"""
import requests
import json
from evidence_logger import api_call, logger

# Current credentials
JWT = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IkRNaEdmT2NPVDQ3ZUN3ekNOWHZLdGxHa3Q2OEIzTzBRIn0.eyJhdWQiOiJiZDQyNzlkYS03ZWE1LTQ3ZDAtODFlZS04M2U5NzI5YmQ5MTEiLCJleHAiOjE3NzA1ODE0MDQsImlhdCI6MTc3MDU3NzgwNCwiaXNzIjoibG9naW4uc3RhZ2luZy1lbnZpc28uaW8iLCJzdWIiOiI4ODU1Y2U0NS1iNzY0LTRhNDctOGQyYy1lNWIxYjIwZDViMWIiLCJqdGkiOiIxNzIyMzEwMi0xZmQ4LTQzOTItODBhOS0xYzAyMzI1NDRkYTAiLCJhdXRoZW50aWNhdGlvblR5cGUiOiJSRUZSRVNIX1RPS0VOIiwidHR5IjoiYXQiLCJlbWFpbCI6ImdhdWNoaWl5QGludGlncml0aS5tZSIsImVtYWlsX3ZlcmlmaWVkIjp0cnVlLCJwcmVmZXJyZWRfdXNlcm5hbWUiOiJnYXVjaGlpeUBpbnRpZ3JpdGkubWUiLCJyb2xlcyI6WyJkZWZhdWx0IHVzZXIgcm9sZSJdLCJhdXRoX3RpbWUiOjE3NzA1NzU5NjgsInNjb3BlIjoib3BlbmlkIG9mZmxpbmVfYWNjZXNzIiwiYXBwbGljYXRpb25JZCI6ImJkNDI3OWRhLTdlYTUtNDdkMC04MWVlLTgzZTk3MjliZDkxMSIsInRpZCI6IjRkZmIyMmQ2LTVhYzMtNDg5Mi1iZmYyLTZhZjY2NjA4ZmRlOCIsInNpZCI6IjZkMGIxNGY5LTI3MzktNGFmMC05MmJmLWE0ZDY1NzAyNDYwOSIsImxhc3ROYW1lIjoiVEVTVCIsImN1c3RvbTp0d29mYWN0b3IiOmZhbHNlLCJjdXN0b206c3NvX3RlbmFudGlkIjowLCJjdXN0b206dXNlcmlkIjoiOTE1MyIsImN1c3RvbTpsYW5ndWFnZSI6ImVuIiwiY3VzdG9tOmlkZW50aXR5cHJvdmlkZXJpZCI6MCwiZmlyc3ROYW1lIjoiR0FVQ0hJSVkiLCJjdXN0b206dGVuYW50aWQiOiIyNDU5IiwibmFtZSI6IkdBVUNISUlZIFRFU1QiLCJjdXN0b206cGVybWlzc2lvbnMiOiJcdTAwMDEiLCJndHkiOlsiYXV0aG9yaXphdGlvbl9jb2RlIiwicmVmcmVzaF90b2tlbiJdfQ.ViopOXQkV3Hjqlx74GuD0PsZkaTvjqPuIZFYyBxtD6U'
OWN_KEY = '0L9t62StCEGkIW5mOu8JvQ=='
OTHER_KEY = 'U4UZXl6SHESlNbYGxlKUFw=='
ACCOUNT = 'gauchiiy@intigriti.me'
TENANT_ID = '2459'

BASE = 'https://api.staging-enviso.io'

# Minimal probe endpoints (read-only, lightweight)
PROBE_ENDPOINTS = [
    ('/systemcenterapi/v1/profiles', 'systemcenter'),
    ('/offercenterapi/v3/offers/287532', 'offercenter'),
    ('/resellercenterapi/v1/categories', 'resellercenter'),
    ('/paymentcenterapi/v1/tenants/adyenconfigtype', 'paymentcenter'),
]

def make_request(endpoint, jwt=None, key=None, test_name=''):
    """Make request with specific auth configuration"""
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if jwt:
        headers['Authorization'] = f'Bearer {jwt}'
    if key:
        headers['x-tenantsecretkey'] = key
    
    try:
        r = requests.get(f'{BASE}{endpoint}', headers=headers, timeout=15)
        return r.status_code, r.text[:150] if r.text else ''
    except Exception as e:
        return 0, str(e)

print('=' * 70)
print('PHASE 1: TRUST GRAPH (TG-1)')
print('=' * 70)
print()

results = {}

for endpoint, service in PROBE_ENDPOINTS:
    print(f'\n[{service}] {endpoint}')
    print('-' * 50)
    
    # Test 1: Baseline (valid JWT + valid key)
    status, resp = make_request(endpoint, JWT, OWN_KEY, 'baseline')
    print(f'  1. JWT+Key (baseline): {status}')
    results[f'{service}_baseline'] = status
    
    # Test 2: Wrong tenant key
    status, resp = make_request(endpoint, JWT, OTHER_KEY, 'wrong_key')
    print(f'  2. JWT+WrongKey: {status}')
    results[f'{service}_wrongkey'] = status
    if status == 200:
        print(f'     [!!!HIGH] Data returned with wrong tenant!')
        print(f'     {resp}')
    
    # Test 3: Missing tenant key
    status, resp = make_request(endpoint, JWT, None, 'no_key')
    print(f'  3. JWT+NoKey: {status}')
    results[f'{service}_nokey'] = status
    if status == 200:
        print(f'     [!] Works without tenant key!')
    
    # Test 4: Missing JWT (key only)
    status, resp = make_request(endpoint, None, OWN_KEY, 'no_jwt')
    print(f'  4. NoJWT+Key: {status}')
    results[f'{service}_nojwt'] = status
    if status == 200:
        print(f'     [!!!HIGH] Works without JWT!')
        print(f'     {resp}')
    
    # Test 5: No auth at all
    status, resp = make_request(endpoint, None, None, 'no_auth')
    print(f'  5. NoAuth: {status}')
    results[f'{service}_noauth'] = status

print()
print('=' * 70)
print('TRUST GRAPH ANALYSIS')
print('=' * 70)

# Analyze results
vulnerabilities = []

for service in ['systemcenter', 'offercenter', 'resellercenter', 'paymentcenter']:
    baseline = results.get(f'{service}_baseline', 0)
    wrongkey = results.get(f'{service}_wrongkey', 0)
    nokey = results.get(f'{service}_nokey', 0)
    nojwt = results.get(f'{service}_nojwt', 0)
    
    print(f'\n{service}:')
    print(f'  Baseline: {baseline}')
    print(f'  WrongKey: {wrongkey} {"[VULN]" if wrongkey == 200 else "[OK]"}')
    print(f'  NoKey: {nokey} {"[VULN]" if nokey == 200 and baseline == 200 else "[OK]"}')
    print(f'  NoJWT: {nojwt} {"[VULN]" if nojwt == 200 else "[OK]"}')
    
    if wrongkey == 200:
        vulnerabilities.append(f'{service}: Cross-tenant data with wrong key')
    if nojwt == 200:
        vulnerabilities.append(f'{service}: Works without JWT')

print()
print('=' * 70)
print('VULNERABILITIES FOUND')
print('=' * 70)
if vulnerabilities:
    for v in vulnerabilities:
        print(f'  [!!!] {v}')
else:
    print('  None - All services properly validate JWT-tenant binding')
    print('  Phase 1 COMPLETE: Good hardening confirmed')

# Save evidence
logger.save_json()
