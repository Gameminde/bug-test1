# Enviso Security Testing - Bug Bounty

Elite-methodology security testing for the Enviso ticketing platform.

## Overview

This repository contains security testing scripts and documentation for the Enviso platform bug bounty program. The testing follows an **invariant-first** approach, focusing on High/Critical severity vulnerabilities.

## Elite Roadmap Phases

| Phase | Goal | Status |
|-------|------|--------|
| **0** | Setup & Instrumentation | ✅ Complete |
| **1** | Trust Graph (TG-1) | ✅ Complete - Good hardening |
| **2** | Access Acquisition | ⚠️ Blocked (403) |
| **3** | Saga Desync (SAGA-1/2) | ⏳ Pending |
| **4** | Financial Logic (FIN-1/2) | ⏳ Pending |
| **5** | Ownership Atomicity (OWN-1) | ⏳ Pending |
| **6** | eLoxx IoT (LOCK-1) | ⏳ Pending |
| **7** | Feature Flags (FF-1) | ⏳ Pending |

## Scripts

| Script | Purpose |
|--------|---------|
| `evidence_logger.py` | Phase 0 - Clean telemetry for distributed testing |
| `phase1_trust_graph.py` | Phase 1 - JWT/tenant binding verification |
| `phase2_access.py` | Phase 2 - Access acquisition probes |
| `high_attacks.py` | HIGH-priority state machine attacks |
| `race_attack.py` | Race condition and info disclosure tests |
| `reseller_attack.py` | Reseller API state manipulation |
| `cross_tenant_test.py` | Cross-tenant isolation tests |
| `jwt_cross_tenant_test.py` | JWT-based cross-tenant tests |

## Documentation

- **TASK.md** - Current task tracker with elite roadmap
- **WALKTHROUGH.md** - Detailed findings and test results
- **IMPLEMENTATION_PLAN.md** - Original attack methodology

## Key Findings

### Security Controls Confirmed ✅
1. **Cross-tenant isolation**: STRONG - All services reject JWT/tenant key mismatch
2. **IDOR protection**: WORKING - Returns 404 for foreign resources
3. **State machine protections**: IN PLACE - Server-side validation
4. **Role-based access**: EFFECTIVE - 403 on unauthorized endpoints

### Remaining Attack Surface (Blocked by Permissions)
- Payment saga races (needs order creation perms)
- Resale split-brain (needs 2 accounts)
- eLoxx device control (needs device access)

## Usage

```bash
# Update JWT in scripts before running
python evidence_logger.py  # Initialize logging
python phase1_trust_graph.py  # Run trust graph tests
```

## Target

- **API**: `api.staging-enviso.io`
- **Tenant**: 2459 (test account)

---

*Testing methodology based on 2026 elite vulnerability hunting standards - invariant-first, not endpoint-first*
