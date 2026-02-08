# **Deep Security Analysis of Smart Locker and Physical Access Management Ecosystems**

## **Executive Summary**

The modernization of physical venue operations has necessitated a convergence of Information Technology (IT) and Operational Technology (OT), giving rise to the "Smart Venue." Within this paradigm, smart locker systems—exemplified by the **Enviso eLoxx ecosystem**—have evolved from standalone mechanical units into complex, cloud-native Cyber-Physical Systems (CPS). These systems integrate sophisticated authentication protocols, real-time telemetry, and granular authorization models to manage access to physical assets. However, this increased connectivity expands the attack surface significantly, introducing risks ranging from remote denial-of-service (DoS) to unauthorized physical access and cross-tenant data leakage.

This report provides an exhaustive security analysis of smart locker architectures, specifically deconstructing the Enviso eLoxx ecosystem across its four critical domains: the **Authorization Center**, **Device Center**, **Locker Center**, and **Locker User Center**. By synthesizing technical documentation, architectural diagrams, and known vulnerability classes in IoT environments, this analysis identifies systemic risks inherent in multi-tenant SaaS locker solutions.

Key findings indicate that while the Enviso architecture leverages industry-standard protocols such as JWT (JSON Web Tokens) and HTTPS, the reliance on static tenant secrets (x-tenantsecretkey) and the physical exposure of edge controllers (GC7) creates distinct vulnerability pathways. The analysis highlights the "Confused Deputy" problem in API authorization, the risk of "Tenant Hopping" via header manipulation, and the critical importance of network segmentation for local controller infrastructure. Furthermore, the report details how the separation of concerns between the cloud control plane and the physical data plane (locks) necessitates rigorous synchronization logic to prevent state desynchronization attacks.

The following sections provide a granular dissection of these systems, offering a roadmap for security architects, venue operators, and integrators to secure the physical-digital interface of modern access management.

## ---

**1\. Introduction: The Convergence of Physical and Logical Access**

### **1.1 The Evolution of Smart Locker Systems**

Historically, locker management was a localized, mechanical discipline. Security relied entirely on the physical integrity of the lock and the custody of a metal key. The transition to electronic locking systems (ELS) introduced local electronic keys (RFID/magnetic stripe) but maintained an "air-gapped" operational model where data resided solely on the lock or a local server.

The contemporary "smart locker" represents a fundamental shift to a connected, data-driven architecture. These systems are nodes in a distributed IoT network, capable of bidirectional communication with cloud-based backend services. In venues such as theme parks, corporate campuses, and fitness centers, these systems must handle high-concurrency transactions, integrate with third-party ticketing and HR systems, and support dynamic allocation models.1 The operational benefits—remote management, occupancy analytics, and seamless user experiences—are substantial, but they inextricably link physical security to network security.

### **1.2 The Enviso eLoxx Paradigm**

The Enviso eLoxx ecosystem, developed by Vintia/Gantner, serves as the primary case study for this analysis. It represents a mature implementation of the "Cloud \+ Edge" IoT model. The architecture migrates the management plane to the cloud (SaaS), specifically the **eLoxx 365** platform, while retaining critical execution logic at the edge via the **GT7 Central Locker Controller (GC7)**.2

This hybrid approach allows for robust centralized management (the **Device Center** and **Locker Center**) while ensuring that local operations can continue during internet outages. However, it also introduces a complex synchronization surface where the "source of truth" regarding locker ownership and state must be constantly reconciled between the cloud database and the local controller's memory.

### **1.3 Threat Landscape and Scope**

The threat model for a smart locker system differs significantly from standard enterprise IT. The impact of a successful exploit is not limited to data exfiltration; it extends to kinetic consequences.

* **Physical Theft:** Unauthorized opening of lockers containing user valuables.  
* **Denial of Service (Physical):** Rendering lockers permanently locked or unlocked, disrupting venue operations.  
* **Privacy Violation:** Tracking user movements and habits through audit logs.4  
* **Ransomware:** Encrypting the backend database, effectively holding physical assets hostage.

This analysis focuses on the logical and physical security controls protecting against these threats, with specific attention paid to the authentication and authorization mechanisms that govern the interaction between users, devices, and the cloud.

## ---

**2\. Architectural Framework of the Enviso eLoxx Ecosystem**

To understand the security posture, one must first deconstruct the architecture into its functional components. The Enviso ecosystem can be conceptualized through four distinct "Centers" of operation, each with specific responsibilities and attack surfaces.

### **2.1 The Four Centers Model**

| Center | Functionality | Primary Technologies |
| :---- | :---- | :---- |
| **Authorization Center** | Identity management (IdP), API authentication, tenant isolation, and permission scoping. | JWT, API Keys, Tenant Secrets, OAuth2 patterns.5 |
| **Device Center** | Management of physical hardware, firmware lifecycle, edge networking, and controller configuration. | GC7 Controllers, Sub-controllers, GAT NET.Locks, TCP/IP, RS-485.1 |
| **Locker Center** | Business logic engine handling state (Free/Occupied), booking rules, rental duration, and payment logic. | SQL Databases, State Machines, REST APIs, Scheduling Engines.2 |
| **Locker User Center** | End-user interfaces for interaction, credential management, and self-service. | LockPal Mobile App, RFID/NFC Media, Kiosks, User Profiles.6 |

### **2.2 Cloud-to-Edge Topology**

The communication topology defines the pathways through which data—and potential attacks—flow.

#### **2.2.1 The Cloud Layer (SaaS)**

The **eLoxx 365** server acts as the central brain. It exposes public-facing REST APIs for integrators and mobile apps.5 It houses the global database of users, transactions, and configurations. Security here relies heavily on web application firewalls (WAF), DDoS protection, and secure API gateways.

#### **2.2.2 The Edge Layer (Fog Computing)**

The **GT7 Central Locker Controller (GC7)** is the critical bridge. It connects northbound to the cloud via the venue's ISP (TCP/IP) and southbound to the lockers via a local fieldbus.1 The GC7 is an intelligent edge device; it downloads configuration tables (allowlists, time schedules) from the cloud to make local access decisions.

* **Security Implication:** The GC7 acts as a "trusted client" to the cloud. If an attacker physically compromises a GC7, they may be able to extract credentials that allow them to impersonate the venue to the cloud backend.

#### **2.2.3 The Field Layer (Peripherals)**

Below the GC7 are **Sub-controllers** and the **GAT NET.Locks** themselves. These communicate over proprietary wired protocols (often RS-485 or specialized Ethernet).1 These links are rarely encrypted to the same standard as internet traffic, relying instead on physical security (being inside the locker cabinet).

## ---

**3\. The Authorization Center: Identity and Access Management**

The **Authorization Center** is the gatekeeper of the ecosystem. It verifies the identity of every entity attempting to interact with the system—whether that entity is a human user, a mobile device, a third-party server, or a locker controller.

### **3.1 The Triple-Header Authentication Model**

Analysis of the Enviso API documentation 5 reveals a composite authentication model that requires three distinct headers for most operations. This "Defense in Depth" approach is designed to validate the *Integrator*, the *Tenant*, and the *User* simultaneously.

#### **3.1.1 x-api-key: Integrator Identification**

* **Mechanism:** A static string issued to software partners (e.g., a ticketing company or venue app developer).  
* **Purpose:** Identifies the *application* making the call. It allows Enviso to rate-limit specific integrations or revoke access to a compromised partner without affecting others.  
* **Security Analysis:** The documentation states, "The API Key is public and should be transferred during each request... It can be transferred in plain text without compromises".5 This implies the API Key acts merely as a Client ID (username) rather than a secret password. Security relies on the x-api-secret (used only for obtaining tokens) or other headers.  
  * **Risk:** If the API Key is treated as a security credential by developers (a common mistake), they might hardcode it in insecure locations. However, Vintia correctly identifies it as a public identifier.

#### **3.1.2 x-tenantsecretkey: Tenant Authorization**

* **Mechanism:** A unique key assigned to each venue (Tenant).5  
* **Purpose:** Routing and Authorization. It tells the backend *which* venue's data is being requested and acts as a proof of authority to act on that venue's behalf.  
* **Security Analysis:** This is a critical architectural pivot point.  
  * **Static Nature:** The documentation warns, "The API Secret is private... and is not retrievable afterward" 5, but specifically regarding the *Tenant Key*, it suggests users "contact Vintia support" to obtain it. This implies a long-lived, static secret. Static secrets are prone to leakage via source code repositories, email threads, or browser history.  
  * **High Value Target:** Possession of the x-tenantsecretkey is equivalent to physical keys for the entire facility. If an attacker obtains this, they can potentially issue commands to any locker in that venue, bypassing user-level checks if the API logic is flawed.

#### **3.1.3 Authorization: JWT Access Token**

* **Mechanism:** A standard JSON Web Token (Bearer Token) obtained after a login exchange.5  
* **Purpose:** Identifies the specific session and user permissions (User Context).  
* **Security Analysis:** JWTs are stateless and efficient.  
  * **Lifecycle:** The token serves as the temporary credential. Security depends on the signing algorithm (RS256 vs. HS256) and the validation of claims (exp, iss, aud).  
  * **Revocation Gap:** A known limitation of JWTs is the difficulty of immediate revocation. If a user is banned, their JWT remains valid until it expires (typically 1 hour). The **Authorization Center** must implement a "deny list" or short expiration times with refresh tokens to mitigate this.

### **3.2 Multi-Tenant Authorization Challenges**

Enviso eLoxx is a SaaS platform hosting multiple tenants.7 The **Authorization Center** is responsible for enforcing strict isolation between these tenants.

#### **3.2.1 The "Tenant Hopping" Risk**

A critical vulnerability in multi-tenant APIs is "Tenant Hopping" or "Cross-Tenant Access".9

* **Scenario:** An attacker has a valid account at Venue A (TenantID: 100\) and obtains a valid JWT. They then capture a request and modify the x-tenantsecretkey header to point to Venue B (TenantID: 200).  
* **Vulnerability:** If the backend uses the header to select the database shard but relies on the JWT only for generic "Is this a valid user?" validation—without checking if the user *belongs* to the target tenant—the attacker gains access to Venue B.  
* **Validation Requirement:** The backend **must** assert that the TenantID implied by the x-tenantsecretkey matches the TenantID embedded in the JWT's claims. Any mismatch must result in immediate rejection and security alerting.

### **3.3 Device Authentication**

While snippets focus on user/integrator auth, device authentication (GC7 to Cloud) is equally critical.

* **Mutual TLS (mTLS):** The gold standard. The GC7 should possess a unique client certificate burned in at manufacturing. This ensures that only genuine Gantner hardware can connect to the Enviso cloud.  
* **Token-Based Device Auth:** Alternatively, the device might use a long-lived API token. If this token is identical across all devices (a "default" key), extracting it from one device compromises the fleet. The "Device Center" likely manages unique credentials for each controller to prevent class-break attacks.

## ---

**4\. The Device Center: Edge Security and Hardware Hardening**

The **Device Center** governs the physical infrastructure. It bridges the gap between digital commands and kinetic action. Security here focuses on the physical hardening of devices and the integrity of the local network.

### **4.1 The GC7 Controller: The Edge Gateway**

The GC7 Controller 1 is a sophisticated Linux-based industrial computer. It hosts a local web server for configuration ("fully web-based setup" 2) and maintains a local database.

#### **4.1.1 Local Network Vulnerabilities**

* **Web Interface Exposure:** The presence of a web-based setup interface is a double-edged sword.  
  * **Risk:** If the venue places the GC7 on a shared network (e.g., "Staff Wi-Fi" or a flat VLAN sharing traffic with POS terminals), an attacker on the same network can access the login page.  
  * **Default Credentials:** Industrial IoT devices famously suffer from default credentials (e.g., admin / 1234). If the integrator fails to change these during commissioning, the "Device Center" is wide open.  
  * **Cross-Site Request Forgery (CSRF):** If the local web interface lacks CSRF protection, an attacker could trick a logged-in admin into clicking a link that reconfigures the controller or opens lockers.

#### **4.1.2 The "Split-Brain" State**

The GC7 must operate offline. This requires it to cache authorization data.

* **Synchronization Latency:** When connectivity is restored, the "Device Center" must reconcile the local state with the cloud.  
* **Attack Vector:** An attacker might disconnect the controller from the internet (jamming Wi-Fi or unplugging Ethernet) to freeze the authorization list. A user whose access was revoked in the cloud might still gain access locally because the revocation command hasn't reached the offline controller.10

### **4.2 Inter-Device Communication (Fieldbus Security)**

The communication between the GC7 and the sub-controllers/locks 1 typically occurs over RS-485 or a proprietary protocol.

* **Lack of Encryption:** Historically, these internal "fieldbus" protocols are unencrypted. Manufacturers assume the wires are physically secure inside the locker bank.  
* **Physical Intrusion:** An attacker renting a locker can potentially drill through the back panel to access the wiring harness.  
  * **Sniffing:** With a logic analyzer, the attacker could capture "Unlock" commands sent to other lockers.  
  * **Replay:** If the protocol uses static command codes without rolling nonces, the attacker can replay a captured "Unlock" signal to open a target locker.  
  * **Injection:** Voltage injection (brute-forcing the solenoid) is a crude but effective bypass if the electronics are not hardened against power surges.

### **4.3 Firmware Lifecycle Management**

The "Device Center" manages firmware updates.11

* **Over-the-Air (OTA) Integrity:** Updates must be cryptographically signed by Gantner. The GC7 must verify this signature before applying the update.  
* **Rollback Attacks:** Attackers may attempt to force the device to downgrade to an older, vulnerable firmware version. Secure Boot and anti-rollback fuses in the hardware are required to prevent this.

## ---

**5\. The Locker Center: Business Logic and Authorization Models**

The **Locker Center** is the decision engine. It translates raw authentication (Who are you?) into authorization (What can you do?). This logic is complex, handling time-based rules, group permissions, and payment status.

### **5.1 Common Authorization Models**

| Model | Description | Security Challenges |
| :---- | :---- | :---- |
| **Fixed Assignment** | 1 User \= 1 Specific Locker (e.g., Staff Lockers). | **Revocation:** Ensuring access is removed immediately upon employee termination. **Credential Sharing:** Preventing users from lending their credential to others. |
| **Dynamic / Free Choice** | User selects *any* open locker. System binds User ID to Locker ID at closure. | **Race Conditions:** Two users claiming the same locker simultaneously. **State Desync:** User thinks they locked it, but the backend didn't register the binding, leaving the locker "Free" for the next user to open. |
| **Booking / Reservation** | User reserves a locker in advance via app. | **IDOR (Insecure Direct Object Reference):** A user manipulating the API to book a locker ID they shouldn't access. **Time-of-Check to Time-of-Use (TOCTOU):** Booking a locker that becomes "Dirty" or "Broken" between reservation and arrival. |

### **5.2 Backend API Validation: Preventing BOLA**

Broken Object Level Authorization (BOLA) is the \#1 API vulnerability (OWASP API Security Top 10).12

* **The Vulnerability:** An attacker sends a request POST /api/lockers/open with { "locker\_id": 123 }. The backend checks that the user is logged in (Authentication) but fails to check if *this specific user* currently rents *Locker 123* (Authorization).  
* **The Validation Logic Requirement:**  
  1. **Identify:** Extract UserID from JWT.  
  2. **Contextualize:** Extract TenantID from Header/JWT.  
  3. **Verify Ownership:** Query the Rentals table: SELECT \* FROM Rentals WHERE LockerID \= 123 AND UserID \= AND Status \= 'Active'.  
  4. **Verify State:** Query the Lockers table: SELECT State FROM Lockers WHERE LockerID \= 123\. Ensure state is not Maintenance or Alarm.  
  5. **Act:** Only if all conditions pass, send the command to the Device Center.

### **5.3 The "Master Override" Problem**

Every locker system has an administrative override (Master Key/Card) for emergencies.

* **Digital Master Keys:** In the eLoxx system, this might be a specific API permission (locker.master\_open) or a special RFID card.  
* **Audit Trails:** The "Locker Center" must immutably log every use of a master override. The recent "Manage logs" permission 13 suggests Vintia is aware of this.  
  * **Risk:** If an administrator with "Full" log management permissions can *delete* logs, they can commit theft with impunity. A "Write-Once-Read-Many" (WORM) log architecture is essential for high-security environments.

## ---

**6\. The Locker User Center: Identity and End-User Interactions**

The **Locker User Center** manages the human interface. It encompasses the mobile app (LockPal), RFID media, and the user's digital identity.

### **6.1 RFID/NFC Credential Security**

Smart lockers often use RFID wristbands or cards.6

* **UID Cloning:** Many legacy systems rely solely on the card's Unique Identifier (UID/CSN). These UIDs can be cloned in seconds using cheap tools (e.g., Flipper Zero, Proxmark3).  
* **Secure Implementation:** The system should use encrypted sectors on the card (e.g., MIFARE DESFire EV2/EV3) with venue-specific keys. This ensures that a cloned UID is insufficient to grant access because the clone cannot respond to the cryptographic challenge from the locker reader.

### **6.2 Mobile App (LockPal) Security**

The LockPal app 6 allows users to operate lockers via smartphone.

* **BLE Communication:** The app likely communicates with the locker via Bluetooth Low Energy (BLE).  
  * **Replay Attacks:** If the app sends a static "Open" command, an eavesdropper can capture and replay it.10  
  * **Mitigation:** The protocol must implement a challenge-response mechanism or Rolling Codes (similar to garage door openers). The locker sends a random nonce; the app signs it with a session key; the locker verifies the signature.  
* **Token Storage:** The app stores the user's JWT or API credentials.  
  * **Risk:** If the phone is rooted or jailbroken, malware can extract these tokens.  
  * **Mitigation:** Use the device's Secure Enclave (iOS) or Keystore (Android) to store sensitive tokens.

### **6.3 User Lifecycle and Privacy**

* **The "Zombie" User:** Vulnerabilities arise when "former" users retain access.10  
  * **Scenario:** A gym member cancels their membership. The cloud updates the database. However, if the GC7 controller is offline, the user's RFID card hash might still be in the local allowlist.  
  * **Real-Time Revocation:** The system must push revocation lists (CRLs) to controllers with high priority.  
* **GDPR Compliance:** The "Locker User Center" handles PII (names, emails, usage history). The system must support "Right to be Forgotten," which conflicts with the immutable audit trails required for security. A common solution is to anonymize the logs (replacing names with hashed IDs) after a retention period.4

## ---

**7\. Realistic Attack Vectors and Vulnerability Analysis**

Based on the architectural analysis and snippets regarding IoT vulnerabilities 9, we can construct realistic attack vectors relevant to the Enviso ecosystem.

### **7.1 Attack Vector A: Cross-Tenant Privilege Escalation (The "Tenant Hop")**

* **Target:** Authorization Center / Cloud API.  
* **Prerequisite:** Attacker obtains a valid x-tenantsecretkey for a target venue (e.g., via social engineering support 5 or extracting it from a kiosk app).  
* **Execution:**  
  1. Attacker logs into their own legitimate account at a different venue (or a dummy venue) to get a valid JWT.  
  2. Attacker sends a request to GET /api/lockers/status but swaps the x-tenantsecretkey header to the target venue's key.  
  3. **Vulnerability:** The backend authenticates the JWT (valid signature) but fails to cross-check that the user in the JWT belongs to the tenant in the header.  
* **Impact:** The attacker receives a map of all lockers in the target venue, including occupancy status and potentially user details (names on lockers). If BOLA exists, they could potentially issue open commands.

### **7.2 Attack Vector B: Local LAN Controller Compromise**

* **Target:** Device Center / GC7 Controller.  
* **Prerequisite:** Physical access to an ethernet port in the venue lobby or compromising the Wi-Fi PSK.  
* **Execution:**  
  1. Attacker scans the subnet for Gantner MAC addresses (OUI lookup).  
  2. Attacker identifies the GC7 IP and browses to the web interface.  
  3. Attacker attempts default credentials (admin/admin) or exploits a known vulnerability in the embedded web server (e.g., an outdated version of lighttpd or busybox).  
  4. **Vulnerability:** Weak local security posture due to reliance on network perimeter security.  
* **Impact:** Full control over the locker bank. The attacker can execute "Open All" commands, disable alarms, or brick the controller.

### **7.3 Attack Vector C: BLE Replay on Locker User App**

* **Target:** Locker User Center / LockPal App.  
* **Prerequisite:** Proximity to a user unlocking their locker.  
* **Execution:**  
  1. Attacker uses a BLE sniffer (e.g., Ubertooth One) to capture the handshake between the LockPal app and the locker/controller.  
  2. If the protocol uses a static "unlock" payload or weak encryption, the attacker saves the packet.  
  3. After the user leaves, the attacker "replays" the packet.  
* **Impact:** Unlocking a specific user's locker.

## ---

**8\. Backend API Validation Strategies**

To mitigate the risks identified in the "Locker Center" and "Authorization Center," the backend API must implement rigorous validation logic. The following table outlines the validation matrix required for a secure POST /open-locker endpoint.

| Validation Step | Purpose | Common Vulnerability (What happens if missing?) |
| :---- | :---- | :---- |
| **1\. Transport Security** | Ensure TLS 1.2+ is enforced. | **Man-in-the-Middle (MitM):** Intercepting API keys and tokens. |
| **2\. Gateway Auth** | Validate x-api-key (Integrator active?) and x-tenantsecretkey (Tenant active?). | **DDoS / Unmetered Access:** Overloading the backend. |
| **3\. Token Integrity** | Verify JWT signature (RS256), expiration (exp), and issuer (iss). | **Identity Spoofing:** Forging tokens. |
| **4\. Context Consistency** | **CRITICAL:** Assert TenantID\_from\_Header \== TenantID\_from\_JWT. | **Tenant Hopping:** Accessing another venue's data. |
| **5\. Ownership Check** | **CRITICAL:** Assert Rental.UserID \== JWT.UserID and Rental.LockerID \== Request.LockerID. | **BOLA / IDOR:** Opening someone else's locker. |
| **6\. State Validation** | Check Locker.State (Maintenance, Alarm, Dirty). | **Safety Hazard / Operational Error:** Opening a broken or cleaning-status locker. |
| **7\. Scope Validation** | Check JWT Scope (locker.open vs locker.read). | **Privilege Escalation:** A read-only integration opening lockers. |

## ---

**9\. Conclusion and Strategic Recommendations**

The Enviso eLoxx ecosystem represents the state-of-the-art in physical access management, offering significant operational advantages through its cloud-native, API-driven architecture. The division into **Authorization**, **Device**, **Locker**, and **User** centers provides a logical separation of concerns that aids in scalability and management.

However, this analysis reveals that the security of the ecosystem is not monolithic; it relies on the correct implementation of controls at every layer. The static nature of the x-tenantsecretkey and the potential for local network compromise of the GC7 controller are the most significant systemic risks.

### **9.1 Strategic Recommendations for Venue Operators and Integrators**

1. **Zero Trust Network Access (ZTNA):** Do not trust the local LAN. Place all GC7 controllers on a dedicated, isolated VLAN with strict Access Control Lists (ACLs) that only allow outbound traffic to the Enviso Cloud IPs. Block all peer-to-peer traffic between devices to prevent lateral movement.  
2. **Secret Management:** Treat the x-tenantsecretkey with the same classification as a root password. Never hardcode it in client-side apps. Use a backend proxy to inject this header, keeping it hidden from the end-user / mobile app.  
3. **Role-Based Access Control (RBAC):** Leverage the new granular roles ("Automatic locker actions," "Manage logs") 13 to enforce Least Privilege. Restrict "Full" log management permissions to a tiny subset of administrators to protect audit integrity.  
4. **Regular Audits:** Monitor the "Manage logs" audit trail for anomalies, such as a single user opening multiple lockers in rapid succession or API calls originating from unexpected IP addresses.

By addressing these architectural and operational vulnerabilities, venues can ensure that their smart locker systems provide robust security commensurate with the physical assets and user privacy they are entrusted to protect.

#### **Sources des citations**

1. eLoxx 365 \- device.report, consulté le février 8, 2026, [https://device.report/m/30be522f6e6510f9110044845fca24d22cc1bf5db348d5b9c04fd26d1f62939a.pdf](https://device.report/m/30be522f6e6510f9110044845fca24d22cc1bf5db348d5b9c04fd26d1f62939a.pdf)  
2. eLoxx Suite: Smart Locker Software for Efficient and Secure \- Gantner, consulté le février 8, 2026, [https://www.gantner.com/en/about-us/blog/smart-locker-software\_bba\_9480](https://www.gantner.com/en/about-us/blog/smart-locker-software_bba_9480)  
3. Gantner eLoxx: Innovative Locker Management Solutions \- Architecture & Design, consulté le février 8, 2026, [https://www.architectureanddesign.com.au/product/gantner-eloxx-innovative-locker-management-solutions](https://www.architectureanddesign.com.au/product/gantner-eloxx-innovative-locker-management-solutions)  
4. Smart Locker Access Control: Features, Security, and Business Benefits \- Signifi Solutions, consulté le février 8, 2026, [https://www.signifi.com/blog/smart-locker-access-control/](https://www.signifi.com/blog/smart-locker-access-control/)  
5. Authentication API \- Vintia help, consulté le février 8, 2026, [https://help.vintia.com/enviso/developers/authentication-api/index.html](https://help.vintia.com/enviso/developers/authentication-api/index.html)  
6. Centrally Supplied Locker Systems \- Gantner, consulté le février 8, 2026, [https://www.gantner.com/en/solutions/smart-locker-systems/centrally-supplied-locker-systems](https://www.gantner.com/en/solutions/smart-locker-systems/centrally-supplied-locker-systems)  
7. Evaluating the Architectural Patterns for Multi- Tenant Deployments \- IJLRP, consulté le février 8, 2026, [https://www.ijlrp.com/papers/2023/12/1246.pdf](https://www.ijlrp.com/papers/2023/12/1246.pdf)  
8. Microsoft 365 Multi-Tenant Architecture \- M365 Maps, consulté le février 8, 2026, [https://m365maps.com/files/Multi-Tenant-Architecture.pdf](https://m365maps.com/files/Multi-Tenant-Architecture.pdf)  
9. Emerging Attacker Exploit: Microsoft Cross-Tenant Synchronization \- Vectra AI, consulté le février 8, 2026, [https://www.vectra.ai/blog/microsoft-cross-tenant-synchronization](https://www.vectra.ai/blog/microsoft-cross-tenant-synchronization)  
10. No Key, No Problem: Vulnerabilities in Master Lock Smart Locks \- USENIX, consulté le février 8, 2026, [https://www.usenix.org/system/files/woot25-diao.pdf](https://www.usenix.org/system/files/woot25-diao.pdf)  
11. SMART LOCKER SYSTEMS \- Gantec, consulté le février 8, 2026, [https://www.gantec.se/app/uploads/brochure\_product\_overview\_lockersystems\_gantner\_en-4.pdf](https://www.gantec.se/app/uploads/brochure_product_overview_lockersystems_gantner_en-4.pdf)  
12. API Security in Connected Systems: Why the Stakes Are Higher Beyond Web Applications, consulté le février 8, 2026, [https://medium.com/@stellatoye2021/api-security-in-connected-systems-why-the-stakes-are-higher-beyond-web-applications-40ad92f2477d](https://medium.com/@stellatoye2021/api-security-in-connected-systems-why-the-stakes-are-higher-beyond-web-applications-40ad92f2477d)  
13. Enviso 4.3 \- Gantner help, consulté le février 8, 2026, [https://help.test.gantner.com/enviso/en/250566-373151-enviso-4-3.html](https://help.test.gantner.com/enviso/en/250566-373151-enviso-4-3.html)  
14. Millions of IoT Devices at Risk From Integrated Cellular Modem Flaws \- Dark Reading, consulté le février 8, 2026, [https://www.darkreading.com/ics-ot-security/millions-of-iot-devices-at-risk-from-flaws-in-integrated-cellular-modem](https://www.darkreading.com/ics-ot-security/millions-of-iot-devices-at-risk-from-flaws-in-integrated-cellular-modem)