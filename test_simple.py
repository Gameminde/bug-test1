"""Minimal cross-tenant test - output status codes only"""
import base64,datetime,hashlib,requests
from datetime import datetime, timezone
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5

TENANTS = {
    'amusementpark': {
        'api_key': 'U4UZXl6SHESlNbYGxlKUFw==',
        'api_secret': """-----BEGIN PUBLIC KEY-----
MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQC5Cgsk9aILmF4mwlHaGGVxjtxC
47ka2WScMUc0/bOCA1I8127XomXOKC2X8B4Zq0xt4CShiV8HyGhI15LnjjWKVpOw
hyjJfrmK5rNy26lw6S8goTX36ZrFK37zL/9hSUsvKCFu7krHqSZ0xz8Pse/sgWu2
yArbVWyUqU/KScTIZwIDAQAB
-----END PUBLIC KEY-----"""
    },
    'attraction': {
        'api_key': '5hY6TIlFH0iiJspcTpJDIQ==',
        'api_secret': """-----BEGIN PUBLIC KEY-----
MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDVNs0dPcjseNHyLNC1UtTkpubj
iZaSMIJkEjsXLrXeg5LEhIF71z6DYSIHr7wQz8xQquLNAc6ZkJ9GE5nebRWpbKLE
3eEp7TihTRo91TjRcmEhszHoxWTio8XPw3Iv8QHz7xVVXz/EqBcvUH6PFOXwgLZx
gHM7f/bUP3lnfjZxewIDAQAB
-----END PUBLIC KEY-----"""
    }
}

def login(tenant):
    t = TENANTS[tenant]
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    message = f"{t['api_key']}_{timestamp}"
    sha_hash = hashlib.sha256(message.encode()).hexdigest()
    rsa_key = RSA.importKey(t['api_secret'])
    cipher = PKCS1_v1_5.new(rsa_key)
    signature = base64.b64encode(cipher.encrypt(sha_hash.encode())).decode()
    response = requests.post(
        'https://api.staging-enviso.io/authenticationapi/v1/login',
        json={'apikey': t['api_key'], 'timestamp': timestamp, 'signature': signature},
        headers={'x-api-key': t['api_key'], 'Content-Type': 'application/json'}
    )
    return response.json()['authToken']

def test(name, token, api_key, tenant_key, endpoint):
    r = requests.get(
        f'https://api.staging-enviso.io{endpoint}',
        headers={
            'Authorization': f'Bearer {token}',
            'x-api-key': api_key,
            'x-tenantsecretkey': tenant_key,
            'Content-Type': 'application/json'
        }
    )
    return r.status_code

print("Getting tokens...")
token_a = login('amusementpark')
token_b = login('attraction')
print("Tokens obtained")
print()
print("CROSS-TENANT TEST RESULTS:")

# Test 1: Baseline (same tenant) 
s1 = test('BASELINE', token_a, TENANTS['amusementpark']['api_key'], TENANTS['amusementpark']['api_key'], '/directsellingapi/v4/offers')
print(f"Test 1 - BASELINE (same tenant): {s1}")

# Test 2: Cross-tenant (A token with B key)
s2 = test('CROSS1', token_a, TENANTS['amusementpark']['api_key'], TENANTS['attraction']['api_key'], '/directsellingapi/v4/offers')
print(f"Test 2 - CROSS (A token + B key): {s2}")

# Test 3: Cross-tenant reversed
s3 = test('CROSS2', token_b, TENANTS['attraction']['api_key'], TENANTS['amusementpark']['api_key'], '/directsellingapi/v4/offers')
print(f"Test 3 - CROSS (B token + A key): {s3}")

print()
print("VERDICT:")
if s1 == 200 and s2 in [401, 403] and s3 in [401, 403]:
    print("TENANT ISOLATION IS WORKING - Cross-tenant attacks blocked")
elif s2 == 200 or s3 == 200:
    print("!!! VULNERABILITY FOUND !!! Cross-tenant access successful")
else:
    print(f"Unexpected results - baseline: {s1}, cross1: {s2}, cross2: {s3}")
