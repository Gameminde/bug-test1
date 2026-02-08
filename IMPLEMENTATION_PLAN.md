# Enviso Bug Bounty Implementation Plan

## Goal Overview

Target the Enviso ticketing and locker management ecosystem for HIGH and CRITICAL severity logic vulnerabilities. Based on exhaustive research, this plan focuses on **7 attack vectors** with highest ROI.

> [!IMPORTANT]
> **Bounty Tiers**: Tier 1 = €3,500 (Critical) | Tier 2 = €2,000 (Critical) | Tier 3 = €1,000 (Critical)
> 
> Focus on **Tier 1** assets: `authenticationapi`, `paymentcenterapi`, `resellingapi`, `ticketwidgetapi`, eLoxx microservices

---

## Target Architecture Summary

```mermaid
graph TB
    subgraph "Cloud Control Plane"
        AUTH[Authentication API]
        DIRECT[Direct Selling API]
        RESELL[Reselling API]
        PAY[Payment API]
        BASKET[Basket Center]
        ORDER[Order Center]
        TICKET[Ticket Widget]
    end
    
    subgraph "eLoxx Domain"
        LOCKER[Locker Center]
        DEVICE[Device Center]
        LUSER[Locker User Center]
        LAUTH[eLoxx Auth Center]
    end
    
    subgraph "Multi-Tenant Layer"
        TENANT_A[Intigriti AmusementPark]
        TENANT_B[Intigriti Attraction]
        TENANT_C[Intigriti Zoo]
        TENANT_D[Intigriti Hotel - Reseller]
    end
    
    AUTH --> DIRECT & RESELL & PAY
    DIRECT --> BASKET --> ORDER
    RESELL --> ORDER
    PAY --> ORDER
    ORDER --> TICKET
    LAUTH --> LOCKER & DEVICE & LUSER
```

---

## Test Credentials Summary

| Tenant | Type | API Key | Use Case |
|--------|------|---------|----------|
| **Intigriti AmusementPark** | Venue | `U4UZXl6SHESlNbYGxlKUFw==` | Booking app access |
| **Intigriti Attraction** | Venue | `5hY6TIlFH0iiJspcTpJDIQ==` | Pay + All feature flags |
| **Intigriti Zoo** | Venue | `o1yNoE4iSkaEcYSX4k0MOw==` | Basic venue |
| **Intigriti Hotel** | Reseller | `oG21r3Z2yUCGWwNZkcGidA==` | Cross-tenant reselling |
| **eLoxx Facility** | Locker | `gkExswVcXE20DoHXtFqMig==` | Locker API testing |

---

## Priority Attack Vectors

### 🔴 Attack 1: Cross-Tenant Privilege Escalation (CRITICAL)

**Bug Class**: Tenant Hopping / Cross-Tenant BOLA

**Hypothesis**: Backend validates JWT signature but fails to verify JWT TenantID matches `x-tenantsecretkey` header

**Test Procedure**:
1. Authenticate to **Tenant A** (AmusementPark) → Get JWT
2. Send request to API with JWT from Tenant A BUT `x-tenantsecretkey` from **Tenant B** (Attraction)
3. If response returns Tenant B data → **CRITICAL vulnerability**

**Endpoints to Test**:
- `GET /ordercenterapi/orders` - Cross-tenant order access
- `GET /capacitycenterapi/events` - Cross-tenant event data
- `GET /directsellingapi/products` - Cross-tenant product catalog

**Expected Result**: 403 Forbidden or error indicating tenant mismatch

---

### 🔴 Attack 2: Payment Logic Race Conditions (HIGH/CRITICAL)

**Bug Class**: Split Payment Double-Spend / ACIDRain

**Hypothesis**: Voucher application and payment processing are non-atomic

**Test Procedure**:
1. Create order with Tenant B (split payment enabled)
2. Send **parallel requests** applying same voucher code
3. Check if voucher applied multiple times
4. Check if order total becomes negative or zero incorrectly

**Alternative Tests**:
- Partial refund arithmetic: Refund bundle item at individual price
- Retry payment abuse: Complete payment, trigger retry, get double ticket
- Payment callback replay: Replay `postbackUrl` webhook

**Endpoints**:
- `POST /paymentcenterapi/pay` - Payment initiation
- `POST /paymentcenterapi/refund` - Refund logic
- Webhook endpoint for payment callbacks

---

### 🔴 Attack 3: Ticket Ownership Double-Spend (HIGH)

**Bug Class**: Non-Atomic Transfer / TOCTOU

**Hypothesis**: Transfer/resale logic doesn't atomically invalidate original ticket

**Test Procedure**:
1. Buy ticket as User A
2. Initiate transfer to User B
3. **Simultaneously** attempt to use original ticket (validate barcode)
4. Check if both User A and User B have valid tickets

**Endpoints**:
- `POST /resellingapi/v1/reservations` - Create resale
- `POST /directsellingapi/v1/transfers` - Transfer ticket
- `GET /ticketwidgetapi/validate/{barcode}` - Barcode validation

---

### 🔴 Attack 4: Reservation Lock Exploitation (MEDIUM/HIGH)

**Bug Class**: Inventory DoS / Lock Timeout Race

**Hypothesis**: Reservation TTL creates race condition window

**Test Procedure**:
1. Reserve tickets via Reselling API (30-min hold)
2. Wait until ~29:59
3. Initiate payment at exact lock expiration
4. Check if payment succeeds but inventory released to another user

**Alternative**: Mass reservation to artificially constrain inventory

**Endpoints**:
- `POST /resellingapi/v1/reservations`
- `DELETE /resellingapi/v1/reservations/{id}`
- `POST /basketcenterapi/checkout`

---

### 🔴 Attack 5: eLoxx Locker BOLA (HIGH/CRITICAL)

**Bug Class**: Broken Object Level Authorization on Physical Asset

**Hypothesis**: Locker open command doesn't verify caller owns rental

**Test Procedure**:
1. Authenticate as User A to eLoxx
2. Get list of lockers (identify Locker owned by User B)
3. Send `POST /eloxxapi/lockers/{lockerId}/open`
4. If locker opens without ownership → **CRITICAL** (physical security bypass)

**Endpoints**:
- `GET /eloxxapi/lockers` - List lockers
- `POST /eloxxapi/lockers/{id}/open` - Open command
- `GET /eloxxapi/rentals` - Rental records

---

### 🔴 Attack 6: Webhook/Postback Spoofing (HIGH)

**Bug Class**: Unauthenticated Webhook → Free Tickets

**Hypothesis**: Payment webhook lacks proper HMAC validation

**Test Procedure**:
1. Create order, capture `orderId`
2. Identify webhook endpoint (from API docs or traffic)
3. Send crafted `POST` to webhook with:
   ```json
   {
     "orderId": "TARGET_ORDER_ID",
     "status": "SUCCESS",
     "amount": 0
   }
   ```
4. Check if order status changes to PAID without actual payment

**Verification**: Order moves to CONFIRMED, barcode generated

---

### 🔴 Attack 7: Feature Flag Bypass (MEDIUM/HIGH)

**Bug Class**: Frontend Feature Gates Without Backend Enforcement

**Hypothesis**: Feature flags checked client-side but not server-side

**Test Procedure**:
1. Use Tenant C (Zoo) which has **fewer** feature flags
2. Try accessing endpoints for features enabled only on Tenant B:
   - Memberships
   - Split payments
   - Webhook configuration
3. If access granted → privilege escalation

**Endpoints**:
- `POST /paymentcenterapi/split` - Split payment (Tenant B only)
- `GET /systemcenterapi/memberships` - Membership management
- `POST /systemcenterapi/webhooks` - Webhook config

---

## API Discovery Tasks

### Phase 1: Endpoint Enumeration

```
# Target base URLs
https://api.staging-enviso.io/authenticationapi
https://api.staging-enviso.io/paymentcenterapi
https://api.staging-enviso.io/resellingapi
https://api.staging-enviso.io/ticketwidgetapi
https://api.staging-enviso.io/basketcenterapi
https://api.staging-enviso.io/directsellingapi
https://api.staging-enviso.io/ordercenterapi
https://api.staging-enviso.io/eventcenterapi
https://api.staging-enviso.io/capacitycenterapi
https://api.staging-enviso.io/guidecenterapi
https://api.staging-enviso.io/pricingcenterapi
https://api.staging-enviso.io/systemcenterapi
https://api.staging-enviso.io/bookingapi
https://api.staging-enviso.io/integrationapi
https://api.staging-enviso.io/reportingcenterapi
```

### Phase 2: Swagger/OpenAPI Discovery

Try these paths on each base URL:
- `/swagger`
- `/swagger-ui`
- `/swagger.json`
- `/openapi.json`
- `/api-docs`
- `/v1/swagger.json`
- `/v2/swagger.json`

### Phase 3: JavaScript Analysis

Scan frontend apps for API calls:
- `https://sales.staging-enviso.io`
- `https://booking.staging-enviso.io`
- `https://trade.staging-enviso.io`
- `https://cloud.staging-enviso.io`
- `https://pay.staging-enviso.io`
- `https://eloxx.staging-enviso.io`

---

## Verification Plan

### Automated Testing (Browser + Burp)

1. **Cross-Tenant Tests**:
   - Use browser to authenticate to each tenant
   - Capture JWT tokens via DevTools
   - Replay requests with swapped `x-tenantsecretkey` header

2. **Race Condition Tests**:
   - Use Burp Intruder with parallel threads
   - Send 10-50 concurrent voucher applications
   - Check for double-spend evidence

3. **BOLA Tests**:
   - Enumerate object IDs from legitimate requests
   - Swap IDs between tenants/users
   - Document any unauthorized access

### Manual Verification

1. **Payment Flow Testing**:
   - Complete real payment flow on staging
   - Capture webhook payloads
   - Attempt webhook replay

2. **Locker Testing**:
   - Login to eLoxx portal
   - Identify locker IDs
   - Test open commands cross-user

---

## Proposed Changes

This is a **security research plan**, not code changes. The deliverables are:

### [Research] API Endpoint Documentation
- Full mapping of all discovered endpoints
- Parameter documentation
- Authentication requirements

### [Research] Vulnerability POCs
- Reproducible proof-of-concept for each finding
- Impact assessment
- CVSS scoring

### [Artifact] Bug Bounty Report Template
- Ready-to-submit reports for each finding
- Clear reproduction steps
- Attack scenario narratives

---

## Out of Scope (Per Program Rules)

> [!CAUTION]
> Do NOT test or report:
> - Rate limiting (explicitly excluded)
> - Missing security headers
> - Self-XSS
> - CORS on non-sensitive endpoints
> - Password complexity/enumeration
> - enviso.io / www.enviso.io (marketing sites)

---

## Immediate Next Steps

1. **API Discovery**: Probe all endpoints for Swagger docs
2. **Authentication Flow**: Get valid JWTs for all 4 test tenants
3. **Cross-Tenant Test**: Execute Attack 1 first (highest ROI)
4. **Document Findings**: Create PoC for any vulnerability found
