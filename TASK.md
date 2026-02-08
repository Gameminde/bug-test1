# Enviso Elite Roadmap - High/Critical Only

## Phase 0: Setup & Instrumentation
- [ ] Create evidence log template (timestamp, account, tenant, endpoint, IDs, state)
- [ ] Establish must-capture headers (x-request-id, trace, correlation-id)
- [ ] Verify ID correlation between services (order/payment/ticket)
- [ ] Stop condition: Can't correlate IDs → don't attempt races

## Phase 1: Trust Graph (TG-1) ✅ PARTIALLY COMPLETE
- [x] JWT + valid tenantsecret (baseline) → Works
- [x] JWT + wrong tenantsecret → 401/403/500 (BLOCKED)
- [x] JWT + missing tenantsecret → Tested
- [ ] Missing JWT + valid tenantsecret
- [ ] JWT + wrong x-api-key (if client-side)
- [x] **Result**: All services uniformly reject mismatches → Good hardening

## Phase 2: Access Acquisition (BLOCKER) ⚠️
- [ ] Identify tenant with Pay/Booking enabled
- [ ] Register as Venue + Reseller (two tenants)
- [ ] Confirm ability to create: basket, order, payment, ticket, resale
- [ ] **Stop condition**: If can't create order → switch tenant

## Phase 3: Saga Desync (HIGH YIELD)
### SAGA-1: Confirmed Without Captured Funds
- [ ] Create basket → capture orderId
- [ ] Initiate payment → get transactionId
- [ ] Force in-between state (throttle/pause)
- [ ] While pending: hit confirm/complete
- [ ] Check: Ticket issued while payment failed?
- [ ] Artifacts: order status JSON, payment status JSON, timestamps

### SAGA-2: Refunded AND Redeemed
- [ ] Issue ticket
- [ ] Trigger redemption (scan/mark-used/validate)
- [ ] Immediately request refund
- [ ] Check: Refund succeeds while used=true?

## Phase 4: Financial Logic
### FIN-1: Partial Refund Arithmetic Overrun
- [ ] Order with multiple line items
- [ ] Partial refunds in different orders (A→B, B→A)
- [ ] Check: Refunded > captured? Negative remaining?

### FIN-2: Idempotency/Replay Failure
- [ ] Retry same refund twice (human speed, two tabs)
- [ ] Check: Two refunds for one transaction?

## Phase 5: Ownership Atomicity (OWN-1)
- [ ] Account A owns ticket
- [ ] A lists for resale
- [ ] Account B buys
- [ ] During settlement: A refunds OR A redeems OR B redeems
- [ ] Check: Dual ownership? A refund after transfer?

## Phase 6: eLoxx Physical/IoT (LOCK-1)
- [ ] Enumerate device/locker IDs from API responses
- [ ] Attempt device action with wrong tenantsecret/venueId/stale JWT
- [ ] Check: Actions accepted with mismatched context?

## Phase 7: Feature Flags (FF-1)
- [ ] Capture config/flags from API responses
- [ ] Flip flags in requests
- [ ] Check: Access to admin endpoints? Payment methods unlocked?

---
## Current Status
**BLOCKED AT PHASE 2**: Current account (trade/reseller) cannot create orders.
**Next Action**: Identify tenant with Pay/Booking enabled OR register new venue.
