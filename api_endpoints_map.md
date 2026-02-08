# Enviso API Endpoints Reference

## Authentication

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/authenticationapi/v1/login` | Get JWT (1hr) + refresh token (30 days) |
| `POST` | `/authenticationapi/v1/renew` | Renew JWT using refresh token |
| `POST` | `/authenticationapi/v1/visitor/exchange-token` | Exchange IDP token for Enviso visitor JWT |

### Required Headers (All Endpoints)
```
Content-Type: application/json
x-api-key: {API_KEY}
x-tenantsecretkey: {TENANT_SECRET}
Authorization: Bearer {JWT_TOKEN}
```

---

## Direct Selling API v4

### Baskets
| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/directsellingapi/v4/baskets` | Create basket (30-min reservation) |
| `GET` | `/directsellingapi/v4/baskets/{id}` | Get basket details |
| `DELETE` | `/directsellingapi/v4/baskets/{id}` | Delete basket |
| `POST` | `/directsellingapi/v4/baskets/{id}/reservations` | Add reservation to basket |
| `DELETE` | `/directsellingapi/v4/baskets/{id}/reservations/{reservationId}` | Remove reservation |

### Discount Codes
| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/directsellingapi/v4/baskets/{id}/discounts/{code}` | Apply discount code |
| `DELETE` | `/directsellingapi/v4/baskets/{id}/discounts/{code}` | Remove discount code |

### Checkout & Orders
| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/directsellingapi/v4/baskets/{id}/checkout` | Convert basket to order |
| `GET` | `/directsellingapi/v4/orders` | List orders |
| `GET` | `/directsellingapi/v4/orders/{id}` | Get order details |
| `POST` | `/directsellingapi/v4/orders/{id}/confirm` | Confirm order (mark as paid) |
| `POST` | `/directsellingapi/v4/orders/{id}/cancel` | Cancel order |

### Products & Offers
| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/directsellingapi/v4/offers` | List available offers |
| `GET` | `/directsellingapi/v4/offers/{id}/products` | Get products for offer |
| `GET` | `/directsellingapi/v4/offers/{id}/availability` | Check availability |

---

## Reselling API (Trade)

### v1 (JWT Auth)
| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/resellingapi/v1/reservations` | Reserve products (30-min hold) |
| `DELETE` | `/resellingapi/v1/reservations/{id}` | Release reservation |
| `GET` | `/resellingapi/v1/offers` | List reseller offers |
| `GET` | `/resellingapi/v1/availability` | Check availability |

### v2 (Key-Based Auth)
| Method | Endpoint | Purpose |
|--------|----------|---------|
| Same endpoints, different auth | Uses x-api-key directly | Simplified auth |

---

## Payment API

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/paymentcenterapi/sessions` | Create payment session |
| `POST` | `/paymentcenterapi/pay` | Process payment |
| `POST` | `/paymentcenterapi/refund` | Process refund |
| `GET` | `/paymentcenterapi/transactions/{id}` | Get transaction status |

### Webhook Endpoints (Postback)
- Payment success callback: `postbackUrl` parameter
- Requires HMAC signature validation

---

## Other Center APIs

| Service | Base Path | Purpose |
|---------|-----------|---------|
| Basket Center | `/basketcenterapi` | Internal basket management |
| Order Center | `/ordercenterapi` | Order lifecycle management |
| Event Center | `/eventcenterapi` | Event/venue configuration |
| Capacity Center | `/capacitycenterapi` | Inventory/capacity management |
| Guide Center | `/guidecenterapi` | Guide/staff management |
| Pricing Center | `/pricingcenterapi` | Dynamic pricing rules |
| System Center | `/systemcenterapi` | System configuration |
| Booking API | `/bookingapi` | Time-slot bookings |
| Integration API | `/integrationapi` | External system sync |
| Reporting Center | `/reportingcenterapi` | Analytics & reports |

---

## eLoxx Locker APIs

| Service | Purpose |
|---------|---------|
| Authorization Center | Locker permission management |
| Device Center | GC7 controller management |
| Locker Center | Locker state & rentals |
| Locker User Center | User-locker bindings |

---

## Test Credentials Quick Reference

| Tenant | Email | API Key |
|--------|-------|---------|
| AmusementPark | Gantner.Intigrity+AmusementPark@gmail.com | `U4UZXl6SHESlNbYGxlKUFw==` |
| Attraction | Gantner.Intigrity+Attraction@gmail.com | `5hY6TIlFH0iiJspcTpJDIQ==` |
| Zoo | Gantner.intigrity+zoo@gmail.com | `o1yNoE4iSkaEcYSX4k0MOw==` |
| Hotel (Reseller) | Gantner.Intigrity+Hotel@gmail.com | `oG21r3Z2yUCGWwNZkcGidA==` |
| eLoxx | eloxx-intigriti@gantner.com | `gkExswVcXE20DoHXtFqMig==` |

---

## Attack Priority Endpoints

### Cross-Tenant Tests
1. `GET /ordercenterapi/orders` - Swap tenant header
2. `GET /directsellingapi/v4/offers` - Cross-tenant product access
3. `POST /directsellingapi/v4/baskets/{id}/checkout` - Cross-tenant checkout

### Race Condition Tests
1. `POST /directsellingapi/v4/baskets/{id}/discounts/{code}` - Parallel voucher apply
2. `POST /paymentcenterapi/pay` - Concurrent payment attempts

### BOLA Tests
1. `GET /directsellingapi/v4/orders/{id}` - Order ID enumeration
2. `POST /resellingapi/v1/reservations` - Reservation ID manipulation
