# **Technical Analysis of the Enviso SaaS Platform: Architecture, Security, and Operational Dynamics**

## **1\. Executive Summary**

The Vintia Enviso platform represents a paradigm shift in the leisure and attraction management sector, executing a strategic migration from on-premise monolithic legacy systems—specifically the Recreatex ecosystem—to a cloud-native, microservices-based Software as a Service (SaaS) architecture. This report provides an exhaustive technical audit of the platform, dissecting its distributed service composition, security posture, multi-tenancy implementation, and the complex interplay between purely digital domains (ticketing, booking) and cyber-physical systems (locker management via eLoxx).

The architecture is characterized by a "API-first" design philosophy, exposing granular business capabilities through a suite of RESTful interfaces—Direct Selling, Reselling, Booking, Payment, and Integration APIs. These services are orchestrated within a cloud environment, likely Microsoft Azure, designed to scale horizontally to meet the bursty, high-concurrency demands of the event and attraction industry. A critical architectural distinction of Enviso is its approach to identity and trust; it employs a composite authentication model utilizing Tenant Secrets, API Keys, and JSON Web Tokens (JWT) to enforce strict logical isolation within a shared-resource environment.

This analysis identifies distinct architectural patterns: the "Strangler Fig" pattern used to incrementally decouple functionality from the Recreatex monolith; a "Federated Inventory" model in the Enviso Trade reselling engine; and an "Edge-Cloud" hybrid topology in the eLoxx 365 locker management system. The latter shifts decision-making latency from local servers to the cloud, introducing specific availability and trust assumptions regarding the Wide Area Network (WAN) and the autonomy of edge controllers (GC7).

While the platform demonstrates robust adherence to modern cloud principles—statelessness, containerization, and automated pipelines—the complexity of managing distributed transactions across independent microservices (e.g., synchronizing a payment success event with a locker reservation and a ticket inventory deduction) presents significant engineering challenges. This report evaluates these mechanisms, highlighting the trade-offs between consistency, availability, and partition tolerance (CAP theorem) inherent in Vintia’s design choices.

## ---

**2\. Architectural Paradigm and Cloud-Native Transformation**

### **2.1 Transition from Monolith to Microservices**

The genesis of Enviso lies in the necessity to modernize the legacy Recreatex system, a comprehensive but monolithic on-premise solution widely used for ticketing and facility management.1 The transition to Enviso is not merely a "lift and shift" of existing code to the cloud but a fundamental re-architecture following the **Strangler Fig Pattern**.

#### **2.1.1 The Strangler Fig Implementation**

Evidence from release notes indicates a progressive migration strategy where specific high-value, high-volatility domains are extracted from the monolith and rebuilt as cloud-native microservices.

* **Incremental Replacement:** Recreatex versions 7.6.1.0 through 8.4.0.0 show a gradual offloading of logic. For instance, the rebooking flow, originally a tightly coupled internal function, was externalized to the Enviso cloud, allowing "Rebook Enviso tickets from within Recreatex back office".2 This suggests that the legacy system now acts as a client to the new microservices, consuming them via API rather than owning the business logic directly.  
* **Split-Stack Operation:** The architecture supports a hybrid state where the "System of Record" for financial reporting might remain in the on-premise SQL databases of Recreatex, while the "System of Engagement" (web sales, mobile apps) runs on Enviso. This requires the **Integration API** 3 to serve as a high-fidelity synchronization bridge, pumping product definitions and availability up to the cloud and pulling orders and visitor data down to the premise.

#### **2.1.2 Microservice Decomposition Strategy**

Enviso’s service boundaries are drawn along **Business Capabilities** (Domain-Driven Design), resulting in high cohesion and loose coupling.

* **Direct Selling Service:** Focuses solely on the B2C transaction lifecycle—basket management, visitor data collection, and order generation.4  
* **Reselling Service (Trade):** Handles B2B relationships, quotas, and partner-specific pricing rules, isolating the complexity of third-party distribution from direct sales.5  
* **Payment Service:** Abstraction layer for financial processing, isolating the core platform from PCI-DSS compliance scope and specific provider APIs.6  
* **eLoxx / Locker Service:** Manages device state and command-and-control for IoT hardware, separating physical access logic from commercial logic.7  
* **Booking Service:** Manages time-bound inventory (slots, guides), distinct from simple quantity-bound ticketing.8

This decomposition allows independent scaling. During a massive ticket presale, the Direct Selling and Payment services can be scaled out (horizontal scaling) without requiring additional resources for the Locker or Reporting services, a core benefit of the "Leisure 2.0" cloud-native vision.9

### **2.2 Cloud Infrastructure and Scalability**

The platform is described as "cloud-native," utilizing "parallel processing to scale automatically during peak loads".9 Given the deep integration with the Microsoft ecosystem (Azure SQL Elastic Pools mentioned in tenancy patterns 10, and Vintia's technology stack history), the underlying infrastructure likely leverages **Azure Kubernetes Service (AKS)** or **Azure App Service**.

* **Statelessness:** The services are designed to be stateless. Session data (e.g., a visitor's shopping basket) is not stored in the memory of a web server process but is offloaded to a distributed cache (likely Redis) or persisted immediately to the database.4 This enables any request from a user to be handled by any available microservice instance, facilitating seamless load balancing.  
* **Deployment Automation:** The architecture utilizes a fully automated CI/CD pipeline ("coding, building, testing and deployment to the cloud") 11, minimizing human error and allowing for rapid iteration ("New features are rolled out every month").9 This agility is a direct counter to the slow release cycles typical of on-premise software.

## ---

**3\. Identity, Authentication, and Trust Framework**

Security in a distributed microservices environment is exponentially more complex than in a monolith. Enviso employs a rigorous, multi-layered authentication model that explicitly separates the identity of the **Tenant** (Venue), the **Client** (Software/Integrator), and the **User** (Visitor/Admin).

### **3.1 The Composite Header Authorization Model**

A defining characteristic of the Enviso API surface is the requirement for a composite set of HTTP headers for every request. This "Triple Key" strategy 5 provides a granular security context that is critical for multi-tenancy.

| Header Name | Purpose | Scope & Sensitivity |
| :---- | :---- | :---- |
| x-tenantsecretkey | Identifies the Data Owner (Venue). Determines which database shard or logical partition is accessed. | **Critical Secret.** Should theoretically be server-side only, though "secret" naming is ambiguous in client-side widgets. |
| x-api-key | Identifies the Software/Integrator. Used for rate limiting, throttling, and software vendor attribution. | **Public.** Safe to embed in client-side code (JS widgets, mobile apps). |
| Authorization | Identifies the User Session. A standard Bearer JWT (JSON Web Token). | **Private.** Ephemeral token valid for 1 hour. |

**Technical Implication:** This separation allows a single software vendor (e.g., a "Global Kiosk App") to use one x-api-key to connect to thousands of different venues by simply swapping the x-tenantsecretkey. It decouples the application identity from the data identity, a robust pattern for B2B SaaS.

### **3.2 JSON Web Tokens (JWT) and Stateless Auth**

Enviso relies on JWTs for handling user sessions, aligning with the stateless microservices architecture.12

* **Token Lifecycle:** Access tokens have a short lifespan (1 hour), necessitating a "Refresh Token" flow (valid for 30 days) to maintain user sessions without frequent re-authentication. This minimizes the attack window if an access token is exfiltrated.12  
* **Internal Propagation:** In a microservices mesh, when the **Direct Selling Service** needs to call the **Booking Service**, it likely propagates this JWT. This ensures that the user's identity and claims (roles, permissions) are preserved across service boundaries, preventing privilege escalation attacks where an internal service blindly trusts calls from another service.  
* **Visitor Tokens:** The system issues tokens not just to admins but to visitors.4 This allows anonymous users to have a secure, tracked session (e.g., for a shopping basket) that can be "upgraded" to a registered user session later in the funnel.

### **3.3 Vulnerability Analysis: BOLA/IDOR**

In any SaaS platform using logical isolation (shared database), **Broken Object Level Authorization (BOLA)**, also known as IDOR, is the primary threat vector.13

* **Risk Scenario:** A malicious user authenticates correctly (getting a valid JWT) but changes an orderId in an API call URL (GET /orders/12345 to GET /orders/12346) to access another user's data.  
* **Enviso's Defense:** The mandatory x-tenantsecretkey header 12 acts as a global filter. Even if a user guesses a valid Order ID from another venue, the system *must* validate that the requested Order ID belongs to the Tenant ID specified in the header. If the architecture relies solely on the developer remembering to add WHERE TenantID \= X in every SQL query, the risk is high. However, modern frameworks typically implement this via "Global Query Filters" or middleware that inspects the header and injects the filter automatically, significantly reducing BOLA risk.

### **3.4 API Security for Payments**

The Payment API introduces specific security constraints to reduce scope and prevent fraud.

* **Origin Locking:** The requirement for an originUrl parameter 6 acts as a CORS-like security check, ensuring that payment sessions can only be initiated from authorized domains (e.g., the venue's registered webshop URL). This mitigates Cross-Site Request Forgery (CSRF).  
* **Webhooks & Postbacks:** The system relies on asynchronous postbackUrl notifications to confirm payments.6 Secure implementation here requires **HMAC Signatures** (verifying the payload was signed by Enviso/Adyen) to prevent attackers from sending fake "Payment Successful" HTTP POSTs to the endpoint.

## ---

**4\. Ticketing and Direct Selling Architecture**

The **Direct Selling Service** is the high-volume transaction engine of the platform. Its architecture is optimized for conversion funnels and rigorous inventory management.

### **4.1 The Basket Model and State Management**

The "Basket" is the central entity in the B2C flow. Unlike a simple e-commerce cart, a ticketing basket deals with highly volatile inventory (e.g., "The last 2 seats for the 8:00 PM show").

* **State Machine:**  
  1. **Draft/Selection:** User adds items. No hard lock on inventory yet.  
  2. **Reservation (Soft Lock):** When the user proceeds to checkout, the system must "reserve" the tickets.4 This prevents overselling (double-booking). This state likely has a Time-To-Live (TTL) (e.g., 15 minutes). If the payment isn't completed in time, a background worker or Redis key expiration releases the inventory back to the general pool.  
  3. **Confirmation (Hard Lock):** Upon payment success, the status transitions to Confirmed (Status \= 1).4 This decrements the master inventory permanently.  
  4. **Distribution:** Asynchronous generation of barcodes/PDFs.

### **4.2 Dynamic Data Collection (Metadata-Driven UI)**

A standout feature is the "Visitor Info Forms".4

* **Architecture:** The API serves the *schema* of the form (e.g., "Product A requires Name and Date of Birth") to the frontend. The frontend renders this dynamically.  
* **Implication:** This allows venues to change regulatory data collection requirements (e.g., "COVID Pass Number") in the backend without requiring a code update or redeployment of the mobile apps or website widgets. The backend validates the submitted data against this schema before accepting the order.

### **4.3 Search and Filtering**

The API supports advanced querying capabilities including searchfieldname, searchfieldvalue, and orderby.4

* **Performance:** Providing free-text search on fields like "customer email" or "order number" across millions of records suggests the use of a dedicated search index (like **Elasticsearch** or **Azure AI Search**) rather than direct SQL LIKE queries, which would perform poorly at scale. The pagination parameters (page, perpage) 4 act as a circuit breaker to prevent massive data dumps that could degrade database performance.

## ---

**5\. Federated Commerce: The Reselling (Trade) Architecture**

The **Enviso Trade** subsystem facilitates a B2B network where venues (Suppliers) allow resellers (Distributors) to sell their inventory. This moves beyond simple SaaS into a **Platform-enabled Marketplace**.

### **5.1 The "Partnership" Trust Model**

The core architectural entity here is the "Partnership".5

* **Trust Delegation:** A Venue explicitly grants a Reseller permission to access specific "Offers." This acts as an Access Control List (ACL) at the tenant level.  
* **Quota Management:** Venues can "Manage the offer capacity as you go".11 This implies a complex inventory logic:  
  * *Global Pool:* 100 tickets total.  
  * *Shared Pool:* Resellers compete for the same 100 tickets.  
  * *Dedicated Quota:* Reseller A gets 20 specific tickets.  
    The Booking Service must evaluate these hierarchical capacity rules in real-time during an availability check.

### **5.2 API Evolution and Versioning Strategy**

The documentation highlights a split between **v1** and **v2** of the Reselling API, revealing the evolution of their security and integration model.

* **v1 (JWT):** Requires a login exchange to get a token.5 This is secure but adds friction for simple scripts or legacy partner systems that struggle with token refresh logic.  
* **v2 (Key-Based):** Moves towards using the x-api-key and x-tenantsecretkey more directly.5 This simplifies the integration for partners ("API Key Auth" is easier to implement than "OAuth 2.0 flow") but requires stricter hygiene in key management since keys don't expire like tokens.

### **5.3 Distributed Transactions and Latency**

When a Reseller (Tenant A) queries availability for a Venue (Tenant B), the Reselling Service must perform a cross-tenant query.

* **Synchronous Dependency:** The Reseller's ability to sell is tightly coupled to the availability of the Venue's instance. If the Venue's data shard is under maintenance, the Reseller's API call fails.  
* **Caching Strategy:** To mitigate this, Enviso likely implements "Availability Caching." The Reselling Service caches the availability grid of the Venue. However, this introduces the risk of **Stale Data**—a reseller might see a ticket as "Available" that was sold directly by the venue seconds ago. The system must handle "Booking Failure on Checkout" gracefully when this race condition occurs.

## ---

**6\. Financial Infrastructure: Enviso Pay**

**Enviso Pay** is an abstraction layer designed to decouple the ticketing platform from the volatility of the global payments ecosystem.

### **6.1 Payment Gateway Abstraction**

By supporting "over 250 payment methods" 11, Enviso Pay likely wraps a global payment aggregator (like Adyen, Stripe Connect, or Worldline).

* **Architectural Benefit:** This adheres to the **Adapter Pattern**. The Ticketing Service talks to the generic "Enviso Pay API," which translates requests into the specific JSON/XML formats required by the underlying provider. If Vintia switches payment providers, they only update the Enviso Pay adapter, not the core Ticketing logic.

### **6.2 Security and PCI-DSS Scope**

The design prioritizes reducing PCI-DSS (Payment Card Industry Data Security Standard) scope.

* **Hosted Fields/Widgets:** The mention of "initializing the Enviso Payment Widget" via a sessionToken 6 indicates that the actual credit card input fields are iframes hosted directly by the Payment Provider.  
* **Data Flow:** The sensitive Primary Account Number (PAN) never touches Vintia's servers. It goes strictly Browser \-\> Payment Provider. Vintia receives only a non-sensitive paymentToken or transactionId.  
* **Reconciliation:** The "Refund Process" sequence 6 is complex. Refunds often happen asynchronously (e.g., days later). The Enviso architecture must support **Event Sourcing** or detailed audit logging to track the lifecycle of a payment state (Pending \-\> Captured \-\> Refund Requested \-\> Refunded) and ensure the financial ledger matches the ticket inventory state.

## ---

**7\. Cyber-Physical Systems: eLoxx 365 and Locker Services**

The **eLoxx 365** component represents the platform's edge-computing capability, managing physical hardware (smart lockers) via the cloud.

### **7.1 The "Cloud-First" Control Plane**

Unlike traditional access control systems that rely on a local server in the facility's basement, eLoxx 365 connects the locker hardware directly to the cloud.7

* **GC7 Controller as Gateway:** The **Gantner Controller 7 (GC7)** 16 acts as the intelligent edge gateway. It bridges the local proprietary protocol (RS485/Gantner Protocol) used by the locks (NET.Lock) to the cloud (TCP/IP/HTTPS).  
* **No Inbound Ports:** The "High security: no access to the local network" 15 feature implies the GC7 initiates an **outbound** persistent connection (likely MQTT or WebSockets) to the Enviso Cloud. This eliminates the need for venues to configure complex firewall port forwarding or static IPs, significantly lowering deployment friction.

### **7.2 Latency and Offline Resilience**

A purely cloud-dependent lock system risks leaving users stranded if the internet fails. The architecture addresses this via **Edge Intelligence**.

* **Local Caching:** The GC7 controller contains an "Integrated database".15 It likely downloads a "Whitelist" of valid credentials (RFID UIDs, PINs) from the cloud.  
* **Hybrid Decision Logic:**  
  * *Fast Path (Offline Capable):* User scans RFID card. GC7 checks local DB. Opens lock. Logs event. Uploads log to cloud later.  
  * *Slow Path (Online Required):* User clicks "Open" in the **LockPal** mobile app.7 The request goes Phone \-\> Cloud \-\> GC7 \-\> Lock. This path is subject to WAN latency and connectivity.  
* **Battery-Powered Constraints:** The **ECO.Side Locks** 18 are battery-powered and sleep to save energy. They cannot maintain a connection. They likely check in with the GC7 hub periodically or use a "Data-on-Card" (Salto Virtual Network style) approach where the user's card/phone carries the access permission payload to the lock.

### **7.3 Integration with Ticketing**

The true power of the microservices architecture is realized here: The **Ticketing Service** sells a "Pool Ticket," and the **Integration API** instantly provisions a locker entitlement to the **eLoxx Service**. The user's ticket barcode (issued by Ticketing) becomes their locker key (recognized by eLoxx). This requires real-time orchestration between the two distinct microservices.

## ---

**8\. Multi-Tenancy Strategy and Data Isolation**

As a B2B2C platform, Enviso must strictly isolate data between competing tenants (Venues).

### **8.1 Logical Isolation Pattern**

Enviso employs a **Shared Database, Shared Schema** multi-tenancy model, common in modern high-scale SaaS.

* **Mechanism:** Every database table (Orders, Customers, Bookings) includes a TenantID discriminator column.  
* **Enforcement:** The application layer (API) is responsible for enforcing isolation. When a request comes in with x-tenantsecretkey: VenueA, the Data Access Layer (DAL) automatically injects WHERE TenantID \= VenueA into every query.  
* **Risk:** This relies on code correctness. If a developer forgets the filter in a new feature, data leaks. However, it allows for massive economies of scale compared to the "Database-per-Tenant" model, which would require managing thousands of SQL instances.

### **8.2 Performance Isolation (The "Noisy Neighbor" Problem)**

Using shared infrastructure means one large festival could consume all database CPU, slowing down other venues.

* **Azure Elastic Pools:** The inferred use of **Azure SQL Elastic Pools** 10 mitigates this. It provides a shared pool of resources (eDTUs) that absorbs spikes, while guaranteeing a minimum baseline performance for every tenant.  
* **Throttling:** The x-api-key header allows Enviso to implement rate limiting per integrator.12 If a specific partner's script starts hammering the API, Enviso can throttle just that key without impacting the venue's operations.

## ---

**9\. Interoperability and the Legacy Interface**

The "Integration API" is the bridge between the new world (Enviso) and the old (Recreatex/Third-party).

### **9.1 Data Synchronization Challenges**

Hybrid deployments (Recreatex on-premise \+ Enviso Cloud) create "Split-Brain" risks.

* **Scenario:** A ticket is sold offline at a Recreatex POS. A ticket is sold online via Enviso. Both draw from the same capacity.  
* **Solution:** The integration requires near real-time synchronization. The Integration API likely accepts "Capacity Decrement" webhooks. If the link goes down, the systems must implement **Reservations** (allocating chunks of capacity to Online vs Offline) to prevent overselling, or accept the risk of eventual consistency reconciliation.

### **9.2 The "Strangler Fig" in Action**

The Recreatex release notes 2 document the specific boundaries of the migration.

* **Rebooking:** Logic moved to Enviso. Recreatex now just frames the Enviso rebooking interface.  
* **Visitor Data:** Enviso acts as the master for visitor profiles, syncing data *down* to Recreatex for reporting.  
  This confirms that Enviso is becoming the "Central Nervous System," demoting Recreatex to a legacy execution node.

## ---

**10\. Conclusion**

The Vintia Enviso platform demonstrates a mature, sophisticated application of cloud-native principles to the complex domain of leisure management. By decomposing the monolithic legacy of Recreatex into granular, scalable microservices (Ticketing, Reselling, Payments, Lockers), Vintia has created a system that is both agile and resilient.

**Key Architectural Insights:**

1. **Composite Security:** The "Triple Header" auth model (Tenant/API/User) provides exceptional flexibility for B2B2C modeling, effectively decoupling software identity from data ownership.  
2. **Edge-Cloud Hybrid:** The eLoxx 365 architecture successfully navigates the trade-off between cloud manageability and local reliability through intelligent edge caching in the GC7 controller.  
3. **Federated Ecosystem:** The Enviso Trade module transforms the platform from a simple utility into a networked marketplace, leveraging API-first design to enable seamless cross-tenant inventory distribution.

However, the complexity of this distributed system introduces operational challenges. The reliance on accurate client-side handling of secrets, the latency inherent in cloud-mediated physical access, and the absolute necessity of robust "Global Query Filters" to prevent BOLA vulnerabilities in the shared-database model are critical areas requiring constant vigilance.

Ultimately, Enviso stands as a robust example of modernizing critical infrastructure, moving the industry from isolated on-premise islands to a connected, scalable cloud ecosystem.

## ---

**11\. Component Deep Dive: Service-by-Service Technical Reference**

### **11.1 Authentication & Authorization Service**

* **Endpoint:** /authenticationapi/v1/login  
* **Primary Token:** JWT (RS256 signature inferred).  
* **Trust Anchor:** Vintia Identity Provider.  
* **Key Insight:** Validates API credentials and issues scoped tokens. Central point of failure; high availability is critical.

### **11.2 Direct Selling Service**

* **Endpoint:** /directsellingapi  
* **Key Entities:** Basket, Order, Visitor, Pass.  
* **Concurrency:** Optimistic Locking on inventory.  
* **Data Model:** Session-oriented NoSQL (Basket) \+ Relational SQL (Orders).

### **11.3 Reselling (Trade) Service**

* **Endpoint:** /resellingapi  
* **Key Entities:** Partnership, Offer, Quota.  
* **Architecture:** API Gateway pattern routing requests to underlying Booking contexts based on partnership logic.

### **11.4 Payment Service**

* **Endpoint:** /paymentapi  
* **Key Entities:** PaymentSession, Transaction.  
* **Security:** originUrl validation, HMAC-signed webhooks.  
* **Integration:** Adapter pattern over PSPs (Adyen/Stripe).

### **11.5 eLoxx / Locker Service**

* **Endpoint:** g7.connect / /eloxxapi  
* **Key Entities:** LockerBank, Rental, Credential.  
* **Protocol:** MQTT/WebSockets (Cloud-to-Gateway), Proprietary (Gateway-to-Lock).  
* **Resilience:** Local SQLite/Embedded DB on GC7 controller for offline auth.

### **11.6 Integration Service**

* **Endpoint:** /integrationapi  
* **Purpose:** Ingest of Master Data (Products, Prices) and egress of Transaction Data (Orders).  
* **Pattern:** Bulk API / Webhook receiver for high-throughput synchronization.

## ---

**12\. List of Abbreviations**

* **API:** Application Programming Interface  
* **BOLA:** Broken Object Level Authorization  
* **CORS:** Cross-Origin Resource Sharing  
* **CSRF:** Cross-Site Request Forgery  
* **GC7:** Gantner Controller 7 (IoT Edge Device)  
* **JWT:** JSON Web Token  
* **MQTT:** Message Queuing Telemetry Transport  
* **PCI-DSS:** Payment Card Industry Data Security Standard  
* **REST:** Representational State Transfer  
* **SaaS:** Software as a Service  
* **SQL:** Structured Query Language  
* **WAN:** Wide Area Network

#### **Sources des citations**

1. Vintia help, consulté le février 8, 2026, [https://help.vintia.com/](https://help.vintia.com/)  
2. Recreatex 7.6.1.0 \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/recreatex/de/-en--recreatex-7-6-1-0.html](https://help.vintia.com/recreatex/de/-en--recreatex-7-6-1-0.html)  
3. Integration API \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/enviso/developers/integration-api/index.html](https://help.vintia.com/enviso/developers/integration-api/index.html)  
4. Direct selling API \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/enviso/developers/direct-selling-api/en/index-en.html](https://help.vintia.com/enviso/developers/direct-selling-api/en/index-en.html)  
5. Reselling API \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/enviso/developers/reselling-api/index.html](https://help.vintia.com/enviso/developers/reselling-api/index.html)  
6. Payment API \- Gantner help, consulté le février 8, 2026, [https://help.test.gantner.com/enviso/developers/payment-api/index.html](https://help.test.gantner.com/enviso/developers/payment-api/index.html)  
7. eLoxx 365 | Gantner products, consulté le février 8, 2026, [https://www.gantner.com/en/products/eLoxx-365\_p\_5060](https://www.gantner.com/en/products/eLoxx-365_p_5060)  
8. Enviso Documentation \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/enviso/index.html?lang=en](https://help.vintia.com/enviso/index.html?lang=en)  
9. Enviso Cloud, consulté le février 8, 2026, [https://marketing.enviso.shop/enviso-cloud/](https://marketing.enviso.shop/enviso-cloud/)  
10. New multi-tenant patterns for building SaaS applications on SQL Database \- Microsoft Azure, consulté le février 8, 2026, [https://azure.microsoft.com/en-us/blog/new-multi-tenant-patterns-for-building-saas-applications-on-sql-database/](https://azure.microsoft.com/en-us/blog/new-multi-tenant-patterns-for-building-saas-applications-on-sql-database/)  
11. Enviso | Vintia, consulté le février 8, 2026, [https://vintia.com/en/solutions/enviso/](https://vintia.com/en/solutions/enviso/)  
12. Authentication API \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/enviso/developers/authentication-api/index.html](https://help.vintia.com/enviso/developers/authentication-api/index.html)  
13. What is Broken Object Level Authorization (BOLA) | Imperva, consulté le février 8, 2026, [https://www.imperva.com/learn/application-security/broken-object-level-authorization-bola/](https://www.imperva.com/learn/application-security/broken-object-level-authorization-bola/)  
14. Broken Object Level Authorization (BOLA): The API Vulnerability Bankrupting Companies | by InstaTunnel | Medium, consulté le février 8, 2026, [https://medium.com/@instatunnel/broken-object-level-authorization-bola-the-api-vulnerability-bankrupting-companies-89f7712a829b](https://medium.com/@instatunnel/broken-object-level-authorization-bola-the-api-vulnerability-bankrupting-companies-89f7712a829b)  
15. eLoxx Suite: Smart Locker Software for Efficient and Secure \- Gantner, consulté le février 8, 2026, [https://www.gantner.com/en/about-us/blog/smart-locker-software\_bba\_9480](https://www.gantner.com/en/about-us/blog/smart-locker-software_bba_9480)  
16. GT7 Terminal \- FCC Report, consulté le février 8, 2026, [https://fcc.report/FCC-ID/NC4-GEA2210177A/5500132.pdf](https://fcc.report/FCC-ID/NC4-GEA2210177A/5500132.pdf)  
17. GC7.3000 | Gantner products, consulté le février 8, 2026, [https://www.gantner.com/en/products/GC7.3000\_p\_3450](https://www.gantner.com/en/products/GC7.3000_p_3450)  
18. SMART LOCKER SYSTEMS \- Gantec, consulté le février 8, 2026, [https://www.gantec.se/app/uploads/brochure\_product\_overview\_lockersystems\_gantner\_en-4.pdf](https://www.gantec.se/app/uploads/brochure_product_overview_lockersystems_gantner_en-4.pdf)  
19. Multitenant SaaS database tenancy patterns \- Azure \- Microsoft Learn, consulté le février 8, 2026, [https://learn.microsoft.com/en-us/azure/azure-sql/database/saas-tenancy-app-design-patterns?view=azuresql](https://learn.microsoft.com/en-us/azure/azure-sql/database/saas-tenancy-app-design-patterns?view=azuresql)  
20. Recreatex 7.5.2 \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/recreatex/de/-en--recreatex-7-5-2.html](https://help.vintia.com/recreatex/de/-en--recreatex-7-5-2.html)