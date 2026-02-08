# Enviso Security Testing - Walkthrough & Results

## Test Session Summary

**Date**: 2026-02-08  
**Target**: Enviso Staging Platform (api.staging-enviso.io)  
**Account Used**: gauchiiy@intigriti.me (TenantID: 2459, UserID: 9153)

---

## Testing Phases Completed

### Phase 1: Cross-Tenant Token Isolation

**Test**: JWT from Tenant A + x-tenantsecretkey from Tenant B

| Endpoint | Result | Status |
|----------|--------|--------|
| systemcenterapi | 500 Error | ✅ Rejected |
| ordercenterapi | 401 Unauthorized | ✅ Rejected |
| offercenterapi | 401 Unauthorized | ✅ Rejected |
| resellercenterapi | 500 Error | ✅ Rejected |

**Conclusion**: Cross-tenant isolation is **WORKING**. Server detects JWT/tenant key mismatch and rejects.

---

### Phase 2: IDOR Testing on User Endpoints

**Test**: Access other user IDs via /systemcenterapi/v1/users/{id}

| User ID | Type | Status |
|---------|------|--------|
| 9153 | Own | 200 OK |
| 9152 | Other | 404 |
| 9154 | Other | 404 |
| 1 | Other | 404 |

**Conclusion**: IDOR appears **BLOCKED**. Only own user ID returns data.

---

### Phase 3: Elite Method #1 - Cross-Service Auth Drift

**Hypothesis**: JWT claims might not be cryptographically bound to x-tenantsecretkey across services.

**Services Tested**:
- ordercenterapi → 401 on cross-tenant
- reportingcenterapi → 403 baseline (no access)
- capacitycenterapi → 403 baseline (no access)
- offercenterapi → 401 on cross-tenant
- resellercenterapi → 500 on cross-tenant

**Conclusion**: **NO AUTH DRIFT FOUND**. All services validate JWT-tenant binding.

---

### Phase 4: Elite Method #2 - Payment Saga Race Conditions

**Hypothesis**: Race between cancel/confirm/refund in async payment flow.

**Access Level**: Limited (trade/reseller role)
- basketcenterapi: 403
- ordercenterapi: 403  
- bookingapi: 403
- paymentcenterapi/tenants/adyenconfigtype: 200 (only config access)

**Conclusion**: Cannot fully test - requires higher privilege or sales admin account.

**Recommendation**: Retest with account that has order creation permissions.

---

### Phase 5: Elite Method #3 - Resale Split-Brain

**Hypothesis**: Eventual consistency bug between Trade and Core during ticket resale.

**Status**: JWT expired (1hr limit) during testing. Endpoints returned 401.

**Attack Pattern Documented**:
1. User A lists ticket for resale
2. User B purchases 
3. RACE: User A attempts refund before ownership transfer completes
4. Check: Both users own same ticket?

**Conclusion**: Requires fresh JWT and two test accounts to fully execute.

---

## Scripts Created

| Script | Purpose |
|--------|---------|
| `cross_tenant_test.py` | Basic JWT/tenant key mismatch test |
| `jwt_cross_tenant_test.py` | JWT-based testing with IDOR checks |
| `elite_method1_auth_drift.py` | Cross-service authorization drift |
| `elite_method2_saga_race.py` | Payment saga race conditions |
| `elite_method3_split_brain.py` | Resale ownership split-brain |

---

## Key Observations

### Security Controls Working
1. **JWT-Tenant Binding**: Server validates that JWT's tenant claims match x-tenantsecretkey
2. **Cross-Tenant Rejection**: Returns 500/401/403, not data
3. **User ID Isolation**: IDOR blocked on user endpoints
4. **Generic Error Messages**: 500 errors return `{"message":"Something went wrong.","code":-1}` (no stack traces)

### Areas for Further Testing
1. Payment saga race conditions (needs higher-privilege account)
2. Resale ownership timing attacks (needs two accounts)
3. Older API versions (v1, v2, v3) for weaker validation
4. WebSocket connections for real-time state manipulation

---

## Phase 6: HIGH State Machine Attacks (Fresh JWT)

**Date**: 2026-02-08 22:15  
**JWT**: Fresh token (exp: 1770581404)

### Attack Vectors Tested

| Attack | Target Invariant | Result |
|--------|-----------------|--------|
| **Offer Activation** | Sell without payment | 400 (blocked) |
| **Cross-Tenant Activation** | Control foreign offers | 401 (rejected) |
| **Pay-Later Manipulation** | 0-day payment bypass | 204 accepted, settings unchanged |
| **Cross-Tenant Pay-Later** | Foreign offer finance | 401 (rejected) |
| **Access Zone Mutation** | Physical access control | 403 (blocked) |
| **Email Sender Spoofing** | Platform phishing | 403 (blocked) |
| **Registration Bypass** | Tenant injection | 422 (validation) |

### Detailed Findings

**Pay-Later Settings**: Server accepts PUT requests (204) but does NOT apply dangerous values. `allowPayLater` remains `false`. Server-side validation working.

**Order IDOR**: Returns 404 for non-existent orders (not 403) - proper response.

**Direct Selling Flow**:
- Basket creation: 403 (role blocked)
- Payment endpoints: 403 
- Order endpoints: 403
- Ticket endpoints: 403

**Reseller API**:
- Partnership/offer requests: 200 (accessible but empty)
- Cross-tenant requests: 500 (error = rejected)
- Venues/partners: 403 (blocked)

---

## Final Verdict

> [!NOTE]
> **NO HIGH or CRITICAL vulnerabilities found** with current account permissions.

### Security Controls Confirmed
1. Cross-tenant isolation: **STRONG**
2. State machine protections: **IN PLACE**
3. Payment endpoints: **ROLE-GATED**
4. IDOR protections: **WORKING**

### Remaining Attack Surface (Requires Escalation)
- Payment saga races (needs order creation perms)
- Resale split-brain (needs 2 accounts)
- Internal admin endpoints (needs admin role)
