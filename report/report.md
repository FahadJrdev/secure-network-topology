---
title: "Securing a Real Small-Business Network"
subtitle: "Topology analysis and secure redesign of the Nordic Green Energy office network"
author: "Ishan — Cyber Networking course project"
date: "December 2026"
abstract: |
  This project takes a real company network that is documented in a public university thesis and studies it from a security point of view. The source is Maria Magnusson's bachelor's thesis *LAN and WLAN planning, deployment, and evaluation* (KTH Royal Institute of Technology, 2013), written with Switch Nordic Green AB (Nordic Green Energy), a Stockholm energy retailer with about 40 employees. The thesis records the office network after the company moved in December 2012: one Internet provider with a 4G backup router, a single gateway, two HP ProCurve switches, four Meru AP301 access points running WPA/TKIP, an open guest Wi-Fi network, a VoIP softphone without traffic prioritisation, and one flat subnet.

  The project reconstructs that topology, separates what the thesis states from what had to be assumed, and identifies six weaknesses. It builds a threat model mapped to MITRE ATT&CK, answers the security questions the company itself asked in the thesis, and proposes a secure redesign: six VLANs, a zone-based firewall with automatic 4G failover, 802.1X Wi-Fi, an isolated guest network with vouchers, Layer 2 protections on the switches, and DSCP-based voice priority. It also gives a three-phase rollout that respects the cost limit that stopped the original Wi-Fi upgrade. A Python graph analysis of single-device failures shows the design's effect. In the network as documented, two devices can each cut off all 40 employees. In the redesign, only the firewall can, and adding a second firewall leaves no single failure that disconnects everyone.
---

# Introduction

## Why a real network

Most course projects in networking design an imaginary company. That makes it easy to pick tidy numbers, but it hides the hardest part of real security work: you inherit a network somebody else built, under constraints you did not choose, and you have to find its weaknesses before an attacker does. This project therefore starts from a real, published network and treats it the way a security consultant would treat a new client.

## The source

The network is documented in a public bachelor's thesis. All real data about the company in this project comes from it.

::: {custom-style="Source Box"}
**Primary data source.** M. Magnusson, *LAN and WLAN planning, deployment, and evaluation*, B.Sc. thesis in Communication Systems, KTH Royal Institute of Technology, Stockholm, 14 February 2013. Examiner: Prof. Gerald Q. Maguire Jr. Industrial supervisor: Majid Jam, Switch Nordic Green AB. Report TRITA-ICT-EX-2013:27. Full text (open access, DiVA archive): <https://www.diva-portal.org/smash/get/diva2:605737/FULLTEXT01.pdf>
:::

::: {custom-style="University Box"}
**University.** KTH Royal Institute of Technology, Stockholm, Sweden: <https://www.kth.se/en>. The thesis was written at the School of Information and Communication Technology, which became part of today's School of Electrical Engineering and Computer Science.
:::

The thesis was written inside the company and published openly by the university, which is what makes it usable here. Every fact about the company in this report is taken from it and cited by page. Where the thesis is silent (for example, exactly which switch port each access point uses), this report says **ASSUMED** and explains the choice.

## Scope and ethics

- This is a **desk study of a historical document** (2012–2013). The company's network has certainly changed since then. Nothing here is a claim about its current security.
- No system belonging to the company was scanned, probed or contacted. All analysis uses the published thesis and a model built from it.
- The diagrams are redrawn for this project. The thesis's own figures are not copied; readers are referred to the original.

## Objectives

1. Reconstruct the company's network topology as documented.
2. Assess it against current security practice and identify concrete weaknesses.
3. Build a threat model that maps each weakness to attacker techniques (MITRE ATT&CK).
4. Answer the security questions the company asked in the thesis.
5. Propose a secure redesign with a VLAN and IP plan, firewall policy and device hardening.
6. Measure the resilience of the old and new designs with a reproducible graph analysis.
7. Give a phased, cost-aware implementation plan and a verification test plan.

# Background: how companies build their networks

## Topology vocabulary

A **physical topology** is how devices are cabled; a **logical topology** is how traffic actually flows (which subnets and VLANs exist, and where routing and filtering happen). Office networks are almost always an **extended star** physically: endpoints connect to access switches, which connect to a central switch or router. Security is mostly a property of the logical topology: two PCs on the same switch can be in completely separate security zones if they are in different VLANs and a firewall sits between those VLANs.

## The hierarchical model and its small-office form

Cisco's campus design guidance describes three layers: **access** (where users connect), **distribution** (aggregation and policy) and **core** (fast transport between distribution blocks) [2], [3]. A 40-person office does not need three physical layers. The standard small-site form is a **collapsed core**: the core and distribution roles are merged into one pair of switches, and access ports hang directly off them or off small edge switches. This is the form used for the redesign in Chapter 6.

## What very large companies do, and why it does not apply here

At the other end of the scale, published designs from Meta [4], Google [5] and LinkedIn [6] replace the hierarchy with **leaf-spine (Clos) fabrics**: many identical switches connected so that any server can reach any other through several equal paths. These designs solve problems of thousands of racks and petabits of east-west traffic. Their lessons that *do* carry down to a small office are general ones: avoid single points of failure, prefer many simple identical parts over one large special one, and automate configuration. Microsoft's **hub-and-spoke** reference [7] is the cloud equivalent of the office firewall pattern used here: shared security services in one hub, workloads in spokes that can only talk through it.

## Security principles used in this project

- **Defence in depth**: no single control is trusted to stop an attack.
- **Least privilege and segmentation**: each group of devices can reach only what it needs.
- **Zero trust for access**: a device is not trusted because it is plugged into the office; users and devices authenticate individually (802.1X).
- **Availability is security**: for a customer-service company, an outage during opening hours is an incident.

# The company and its network as documented

## The company

| Fact | Value (thesis page) |
|----|-----------|
| Company | Switch Nordic Green AB, trading as Nordic Green Energy (title page) |
| Business | Energy (electricity) retailer (abstract) |
| Size | About 40 employees (abstract) |
| Location | Stockholm office; one department in Finland that may later move (abstract, p. 2) |
| Critical function | In-house customer service using VoIP; downtime must be minimal 09:00–16:00 on weekdays (p. 1) |
| Applications | "A lot of the work, by all departments, is done by programs running on remote servers" (abstract) |
| Network work | Office move during the first weekend of December 2012 (p. 10); network help from the IT firm CAG (p. 13) |

## Documented network facts

| Element | What the thesis records | Page |
|----|------------|--|
| Internet | One ISP agreement; a 4G router in the new office as backup if the fixed line fails | 7 |
| Gateway | Described generically as router + firewall; model not stated | 3–4 |
| Switches | HP ProCurve, 24-port and 48-port; the IT room houses two switches | 12–13 |
| Cabling | Cat5 laid from the IT room to customer support; later cabling to floor jacks | 13–14 |
| Conference rooms | A small switch under each table once floor cabling is done | 13 |
| Wireless | Meru Networks; four Meru AP301 access points on the ceiling | 10, 13 |
| Wi-Fi standard | 2.4 GHz, IEEE 802.11b/g, unchanged after the move | 14 |
| Wi-Fi security | Staff WLAN WPA/TKIP; guest WLAN open | 11, 14 |
| Wi-Fi problems | Users disconnected when many share one AP; login failures fixed by AP firmware upgrade | 1, 11 |
| Voice | Uno softphone ("Uno Mjuk") on PCs; voice traffic not prioritised over data | 1, 5 |
| Addressing | Wi-Fi users should stay in one subnet so calls survive roaming | 7 |
| Remote access | Employees with a VPN on their laptop can reach the system remotely | 11 |
| Printing | Ringdale FollowMe print with employee access cards | 12 |
| Passwords | Staff and guest Wi-Fi passwords changed manually every six months | 9 |
| Upgrade decision | Upgrading APs to 802.11n rejected: almost as expensive as wiring the LAN | 15 |
| Future work | Monitor WLAN traffic; separate and rate-limit the open guest WLAN | 15 |

The floor plan (thesis Figure 3, p. 13) shows the departments: Customer Support, Reskontra/Backoffice, Back Office, Elhandel (energy trading), System/IT, Ekonomi (finance), CRM Team/Marknad (marketing) and Försäljare (sales), plus the IT room, conference rooms with projectors and TV monitors, and the positions of LAN jacks and Wi-Fi access points.

## Reconstructed topology

![Figure 1. As-documented topology of the Nordic Green Energy office (redrawn). Devices and facts come from Magnusson (2013). The exact port-to-port wiring is not given in the thesis and is drawn as a plausible layout (ASSUMED). Red labels W1–W6 mark the weaknesses analysed in Chapter 4.](../figures/fig-as-documented.png)

**Assumptions made to draw it** (ASSUMED):

- The gateway connects to the 48-port switch, which connects to the 24-port switch (a daisy chain is the most common layout for two switches in a small IT room).
- Two access points are cabled to each switch, and the finance and System/IT wired PCs are on the 24-port switch.
- For the analysis, the 40 employees are split as 12 in customer support (wired), 8 in finance and IT (wired) and 20 on Wi-Fi (10 in each half of the office). The thesis gives only the total.

# Security assessment

Each weakness below is stated, then tied to evidence in the thesis, then explained in terms of what an attacker could do.

## W1. One gateway, no device redundancy

**Evidence.** One generic gateway sits between the whole office and the Internet (p. 3–4). The 4G router protects against the *line* failing (p. 7), not against the gateway itself failing.

**Impact.** The gateway is a single point of failure. If it fails during opening hours, customer support cannot reach the remote application servers or make VoIP calls. The resilience analysis in Chapter 8 confirms it: losing the gateway cuts off 40 of 40 employees.

## W2. One flat network

**Evidence.** The thesis recommends that Wi-Fi users stay in one subnet so VoIP calls survive roaming (p. 7) and mentions no VLANs in the implementation. Staff PCs, finance PCs, printers, conference-room equipment and the guest Wi-Fi all share the same broadcast domain.

**Impact.** Anyone on the network, including a guest, can reach every other device directly. This enables network discovery and scanning, ARP cache poisoning to place the attacker in the middle of conversations, rogue DHCP servers, and easy lateral movement to the finance PCs. A flat network turns one compromised laptop into a compromised office.

## W3. Staff Wi-Fi on WPA/TKIP with a shared password

**Evidence.** "The security on the WLAN is WPA/TKIP" (p. 11, p. 14). The password is shared and rotated manually every six months (p. 9).

**Impact.**

- TKIP was a stop-gap designed in 2003 to run on WEP-era hardware. It was **deprecated in IEEE 802.11-2012** and has known weaknesses that allow packet decryption and injection on a TKIP network (Beck and Tews, 2009 [12]).
- Any WPA/WPA2 network using a **pre-shared key** can be attacked offline: an attacker who captures one handshake can try passwords on their own hardware at high speed, without touching the network again.
- A shared password cannot be revoked for one person. Everyone who left the company in the last six months still knows it.
- TKIP also blocks the faster 802.11n rates, because 802.11n's high-throughput rates require AES-CCMP. This is a likely contributor to the congestion problems the thesis reports.

**Correction to the source.** The thesis states that WPA2 "uses a longer key" and that it "eliminates the problem associated with short pass phrases" (p. 5, p. 8). Neither is accurate. WPA and WPA2 both derive the same 256-bit key from the passphrase. The real difference is the cipher: WPA2 replaces TKIP (built on RC4) with CCMP (built on AES). A short WPA2 passphrase is just as vulnerable to an offline dictionary attack as a WPA one. Spotting this is part of the assessment: security documentation can itself be wrong.

## W4. Open guest Wi-Fi on the company network

**Evidence.** "The guest WLAN is open" (p. 14). The thesis's own future-work section says it "could be vulnerable to security attacks" and should be separated and rate-limited (p. 15).

**Impact.** An open network has no encryption over the air, so every guest's traffic can be read by anyone nearby. If the guest network is bridged into the same flat network (W2), a visitor or someone in the car park can reach internal devices. It also uses the same four 2.4 GHz access points as staff, so guest traffic competes directly with staff VoIP.

## W5. Voice traffic is not prioritised

**Evidence.** "The traffic associated with VoIP calls is not prioritised over other data traffic" (p. 1). The thesis sets a target of less than 5 % packet loss for voice (p. 7).

**Impact.** This is an availability weakness. A large download or a backup can degrade customer calls, and customer support is the company's critical function. It also makes the network easier to disrupt deliberately: a single device flooding traffic degrades every call.

## W6. Weak authentication and management practices

**Evidence.** Shared passwords rotated every six months (p. 9). The company asked whether MAC filtering was needed (p. 9). The thesis does not describe how the switches and access points are managed.

**Impact.** Without per-user authentication there is no record of *who* connected, and no way to remove one person's access. MAC filtering, which the company considered, does not help: MAC addresses are sent unencrypted in every frame and can be copied in seconds. Because the management plane is not described, this report treats it as unprotected by default and hardens it explicitly (Chapter 6).

## Additional exposures

- **Floor jacks and under-table switches** in conference rooms (p. 13) are physical network ports that visitors can reach. Anything plugged in joins the flat network.
- **VPN for laptops** (p. 11) is an Internet-facing login. Without multi-factor authentication it is a target for password guessing and credential reuse.
- **Printers and multifunction devices** often run old firmware and store scanned documents. On a flat network they become a pivot point.

# Threat model

## Assets and attackers

| Asset | Why it matters |
|---|---|
| Customer support calls (VoIP) | Core business function; availability during opening hours |
| Access to the remote application servers | All departments' work depends on it |
| Finance (Ekonomi, Reskontra) PCs | Billing and payment data |
| Employee credentials | Unlock the VPN and the remote applications |
| Network devices | Whoever controls them controls all traffic |

| Attacker | Realistic capability |
|---|---|
| Opportunist within Wi-Fi range | Joins the open guest network, captures handshakes |
| Visitor in the office | Plugs a laptop or small device into a floor jack |
| Former employee | Knows the shared Wi-Fi password |
| Remote attacker | Phishes credentials, guesses VPN passwords |
| Malware on one staff PC | Moves laterally across the flat network |

## Threats mapped to ATT&CK

| # | Threat | Weakness | MITRE ATT&CK technique | Control in the redesign |
|-|------|---|-----|-------|
| T1 | Guest or car-park attacker scans the internal network | W2, W4 | T1046 Network Service Discovery | Guest VLAN with Internet-only firewall policy; AP client isolation |
| T2 | Eavesdropping on open guest Wi-Fi or a TKIP network | W3, W4 | T1040 Network Sniffing | WPA2/WPA3-Enterprise for staff; guest SSID with WPA2 or captive portal over HTTPS |
| T3 | ARP poisoning to intercept traffic | W2 | T1557.002 ARP Cache Poisoning | Dynamic ARP inspection; segmentation |
| T4 | Rogue DHCP server redirects users | W2 | T1557.003 DHCP Spoofing | DHCP snooping, trusted uplinks only |
| T5 | Ex-employee joins with the shared password | W3, W6 | T1078 Valid Accounts | 802.1X with per-user accounts, disabled on departure |
| T6 | Rogue device in a floor jack | Exposure | T1200 Hardware Additions | 802.1X / MAB on wired ports; unused ports shut in a black-hole VLAN; BPDU guard |
| T7 | Password guessing on the VPN | Exposure | T1110 Brute Force; T1133 External Remote Services | MFA, account lockout, geo-restriction |
| T8 | Lateral movement from a staff PC to finance | W2 | T1021 Remote Services | Separate finance VLAN; firewall denies staff-to-finance |
| T9 | Traffic flood degrades calls | W5 | T1498 Network Denial of Service (internal) | QoS with voice priority; per-port storm control; guest rate limit |
| T10 | Sniffing management passwords (Telnet/HTTP) | W6 | T1040 Network Sniffing | SSH and HTTPS only; management VLAN; authorised-manager lists |
| T11 | Phishing leads to malware download | — | T1566 Phishing | DNS filtering and IPS on the firewall; endpoint protection (out of scope) |
| T12 | Gateway failure during opening hours | W1 | Not an attack (availability) | Dual WAN with automatic failover; optional firewall HA pair |

# Secure redesign

## Design goals

1. Keep what works and fits the budget: the two HP ProCurve switches, the cabling, and (in phase 1) the four access points.
2. Separate devices into zones by trust level and route every zone-to-zone flow through the firewall.
3. Authenticate people, not passwords: per-user 802.1X on Wi-Fi and, where practical, on wired ports.
4. Meet the thesis's own requirements: one subnet for roaming Wi-Fi users and stable VoIP for customer support.
5. Remove single points of failure where the cost is justified.

## Proposed topology

![Figure 2. Proposed secure topology (redrawn). A firewall with two WAN links replaces the generic gateway, the two existing switches become a collapsed core joined by an LACP bundle, the customer-support switch is uplinked to both, and access points alternate between switches so that each half of the office keeps Wi-Fi if one switch fails. A second firewall in an HA pair is optional.](../figures/fig-proposed.png)

Key changes compared with the network as documented:

- **Firewall (UTM) instead of a generic gateway.** It performs routing between VLANs, stateful filtering, intrusion prevention, DNS filtering, the remote-access VPN with MFA, and a site-to-site IPsec tunnel to the remote application servers (ASSUMED: the servers' location is not stated in the thesis, so a tunnel to the hosting provider or a TLS-only connection are both acceptable).
- **Dual WAN with automatic failover.** The 4G router becomes the firewall's second WAN interface. The firewall probes the primary line and switches to 4G within seconds, instead of someone moving a cable by hand.
- **Collapsed core.** SW-48 and SW-24 are joined by an LACP bundle (two cables acting as one) and each connects to the firewall. Losing either cable or either switch no longer separates the office from the firewall.
- **Dual-homed customer-support switch.** The most critical department is uplinked to both core switches. Spanning tree (or the LACP bundle) blocks the loop until a link fails.
- **Access points alternate between switches** (AP1 and AP3 on SW-48, AP2 and AP4 on SW-24), so both halves of the office keep Wi-Fi coverage if one switch fails.

## VLAN and IP addressing plan

The site uses 10.20.0.0/16 (any private range works). Subnet sizes are chosen for current headcount with room to double.

| VLAN | Name | Subnet | Gateway | Usable hosts | Members |
|--|----|-----|----|---|--------|
| 10 | STAFF | 10.20.10.0/24 | 10.20.10.1 | 254 | Staff PCs and Wi-Fi devices (customer support, sales, marketing, back office, trading) |
| 20 | FINANCE | 10.20.20.0/26 | 10.20.20.1 | 62 | Ekonomi and Reskontra PCs, wired and via 802.1X on Wi-Fi |
| 30 | PRINT | 10.20.30.0/28 | 10.20.30.1 | 14 | FollowMe printers and multifunction devices |
| 40 | GUEST | 172.16.40.0/24 | 172.16.40.1 | 254 | Guest Wi-Fi only, Internet access only |
| 50 | AV-IOT | 10.20.50.0/27 | 10.20.50.1 | 30 | Projectors, TV monitors, conference-room equipment |
| 99 | MGMT | 10.20.99.0/27 | 10.20.99.1 | 30 | Switch, AP and firewall management interfaces; RADIUS |
| 999 | BLACKHOLE | none | none | 0 | Unused ports and trunk native VLAN; nothing is ever routed |
| — | VPN pool | 10.20.200.0/26 | — | 62 | Remote-access VPN clients |

Management addresses (ASSUMED numbering): firewall 10.20.99.1, RADIUS 10.20.99.10, SW-48 10.20.99.11, SW-24 10.20.99.12, customer-support switch 10.20.99.13, AP1–AP4 10.20.99.21–24.

The guest network uses a different private range (172.16.x.x) on purpose. A rule that blocks 10.0.0.0/8 then blocks guests from every internal subnet at once, and a guest address in a log entry is recognisable at a glance.

**The roaming requirement is still met.** The thesis wanted Wi-Fi users in a single subnet so calls survive moving between access points (p. 7). In this design every staff device on Wi-Fi lands in VLAN 10 on every access point, so a softphone keeps its address while roaming. Segmentation happens *between* groups of users, not between access points.

## Wireless design

| SSID | Security | VLAN | Notes |
|---|-----|----|-----|
| NGE-Staff | WPA2-Enterprise (802.1X, AES-CCMP); WPA3-Enterprise when the APs support it | 10, or 20 for finance users (dynamic VLAN from RADIUS) | Per-user login with the existing staff account; PEAP needs only a server certificate, EAP-TLS adds client certificates |
| NGE-Guest | Captive portal with time-limited vouchers, or WPA2-Personal with a rotating key | 40 | Client isolation on, bandwidth limit per client and in total, Internet only |

Moving from TKIP to AES-CCMP is a configuration change if the AP firmware supports WPA2, which 802.11i-era enterprise access points generally do (verify on the Meru controller before changing). Phase 3 replaces the APs with 5 GHz-capable Wi-Fi 6 models and enables WPA3. This addresses the congestion that the 802.11b/g APs could not, but only when the budget allows. That is the same trade-off the company made in 2013 (p. 15).

## Firewall zone policy

Default rule: **deny**. Only the flows below are allowed, and all denied flows between internal zones are logged.

| From \\ To | Internet | STAFF | FINANCE | PRINT | AV-IOT | MGMT |
|---|---|---|---|---|---|---|
| STAFF | Allow (web, VPN to servers, softphone) | — | Deny | Allow print ports | Allow casting | Deny |
| FINANCE | Allow | Deny | — | Allow print ports | Allow casting | Deny |
| PRINT | Updates only | Deny (replies only) | Deny | — | Deny | Deny |
| GUEST | Allow web and DNS, rate-limited | Deny | Deny | Deny | Deny | Deny |
| AV-IOT | Updates only | Deny (replies only) | Deny | Deny | — | Deny |
| MGMT | Updates, NTP | Allow (admin) | Allow (admin) | Allow (admin) | Allow (admin) | — |
| VPN users | — | Allow by group | Allow finance group only | Allow | Deny | Admins with MFA only |

"Replies only" means the firewall's stateful tracking lets answers to permitted connections return, while the device itself cannot start a connection into that zone.

## Switch hardening (Layer 2)

| Control | What it stops | Threat |
|------|-----|--|
| DHCP snooping; only uplinks trusted | Rogue DHCP servers | T4 |
| Dynamic ARP inspection (ProCurve: ARP protection) | ARP poisoning | T3 |
| 802.1X on user ports, MAB for printers and AV | Unknown devices in floor jacks | T6 |
| BPDU guard on edge ports | Loops and rogue switches under tables | T6, T9 |
| Unused ports disabled and placed in VLAN 999 | Live jacks nobody watches | T6 |
| Trunks: allowed-VLAN list, native VLAN 999, no auto-negotiation | VLAN hopping | T1 |
| Storm control on access ports | Broadcast floods | T9 |
| SSH and HTTPS only, management only from VLAN 99, authorised-manager list | Credential sniffing, takeover | T10 |
| Central logging (syslog) and NTP | Lost evidence; wrong timestamps | All |

The production switches are HP ProCurve, and Appendix B gives the matching ProCurve commands. Older ProCurve models do not all support every feature, so check the model's feature list. Appendix A gives the same design in Cisco IOS syntax for the course lab in Packet Tracer.

## Voice quality

The Uno softphone runs on the PCs (p. 5), so a separate voice VLAN for desk phones does not apply. Instead:

1. **Mark** softphone traffic at the source: a Windows Group Policy QoS rule sets DSCP 46 (Expedited Forwarding, RFC 3246 [14]) on the softphone application's traffic.
2. **Trust** DSCP on the switch ports and the firewall, and serve EF first (RFC 4594 [15]).
3. **Wi-Fi**: WMM maps DSCP 46 to the voice access category, which gets priority over the air.
4. **Protect the uplink**: rate-limit the guest VLAN and give EF priority on the WAN interfaces, including the 4G link.

## Answering the company's own questions

The thesis lists questions the company raised (p. 9). The redesign answers them:

| Company's question | Answer |
|---|---|
| Do we need MAC address filtering? | No. MAC addresses are visible in every frame and easy to copy, so filtering gives a false sense of security. Use 802.1X, and MAB only for devices that cannot do 802.1X (printers, projectors), placed in restricted VLANs. |
| Do we need to buy a certificate? | For PEAP, the RADIUS server needs a certificate that laptops trust. An internal certificate authority is enough; a public certificate is not needed. EAP-TLS also needs a certificate on every client. |
| Should connecting require more than a network password? | Yes: per-user credentials through 802.1X, so access can be withdrawn from one person without changing anyone else's. |
| Can the guest password change weekly, daily, or per visitor? | Yes. A captive portal with vouchers gives every visitor a code that expires. This removes the six-monthly manual change and the shared secret that never really expires. |

# Implementation plan

The original Wi-Fi upgrade was cancelled because it cost about as much as rewiring (p. 15). The plan is therefore phased so that most of the risk is removed before any money is spent.

| Phase | Work | Cost | Weaknesses addressed |
|---|---------|---|---|
| 0: configuration only | Enable WPA2 with AES on the staff SSID; put guests in their own VLAN with Internet-only rules; disable unused switch ports; switch management to SSH and HTTPS; back up all configurations | None (staff time) | W3 (partly), W4, W6 |
| 1: low cost | Firewall/UTM with dual WAN (4G failover), VLANs 10–99, DHCP snooping and ARP protection, RADIUS (for example Windows NPS) and 802.1X on Wi-Fi, MFA on the VPN, DSCP marking for the softphone | One firewall and licences | W1 (partly), W2, W3, W5, W6 |
| 2: resilience | LACP between the core switches; second uplink for the customer-support switch; spare switch on the shelf; optional second firewall | Cables and a spare; optional second firewall | W1 |
| 3: refresh | Wi-Fi 6 access points with 5 GHz and WPA3; 802.1X on wired ports; Wi-Fi traffic monitoring (the thesis's own future work) | New APs | W3 (fully), capacity |

Each phase is scheduled outside 09:00–16:00 on weekdays, as in the original move (p. 10–12), with the old configuration saved so it can be restored quickly.

# Evaluation

## Method: single-device failure analysis

To compare designs objectively, each network is modelled as a graph: devices are nodes and cables are edges. The script `analysis/resilience.py` (NetworkX) removes each infrastructure device in turn and counts the employees who can still reach the remote application servers, which are reached through the Internet. Three designs are compared:

- **As documented**: the reconstructed 2013 network (Figure 1), with the 4G backup counted as working.
- **Proposed, one firewall**: Figure 2 without the optional second firewall.
- **Proposed, firewall HA pair**: Figure 2 with the second firewall.

The user split (12 customer support, 8 finance and IT, 20 on Wi-Fi) is ASSUMED, as explained in Chapter 3. The results are reproducible with `python analysis/resilience.py`.

## Results

![Figure 3. Share of employees who still reach the servers after each single device fails. GW/FW1 is the gateway in the as-documented network and the (first) firewall in the redesign.](../figures/fig-resilience.png)

| Measure | As documented | Proposed, one firewall | Proposed, HA pair |
|---|---|---|---|
| Infrastructure devices | 10 | 10 | 11 |
| Links | 18 | 20 | 25 |
| Devices whose failure cuts off **everyone** | 2 (gateway, SW-48) | 1 (firewall) | 0 |
| Devices whose failure cuts off **anyone** | 4 | 3 | 2 |
| Worst single failure | 0 % of staff connected | 0 % | 70 % |
| Average share connected after one failure | 72.5 % | 85.0 % | 95.5 % |

## Interpretation

- **The 48-port switch was as dangerous as the gateway.** Because everything passes through it in the daisy chain, losing SW-48 cut off all 40 employees. The thesis does not mention this. It is a direct result of how two switches are usually wired in a small IT room, and it shows why the analysis is worth doing.
- **The redesign removes switch failures as a whole-office risk.** With LACP and dual uplinks, losing either core switch costs at most the 8 wired users plugged directly into it (80 % stay connected).
- **The firewall is the remaining single point of failure.** The cost-effective option is a cold spare with a saved configuration; the HA pair is justified only if an outage of an hour or two during opening hours is unacceptable.
- **The customer-support switch is still a single device** for the 12 users plugged into it (70 % stay connected). Splitting those desks across two small switches, or keeping a pre-configured spare, closes this gap cheaply.
- **The ISP line was already covered** by the 4G backup in every design. The redesign makes the failover automatic rather than manual.

## Limitations

- The wiring and user split are assumptions; the conclusions about the gateway and the firewall do not depend on them, but the exact percentages do.
- The model treats each device as working or failed. It does not model partial failures, capacity during failover (the 4G link is slower), or Wi-Fi coverage overlap in detail.
- Security controls are evaluated by reasoning and by the test plan below, not by measurement on the real network, which this project deliberately did not touch.

## Verification test plan

These tests are run in the Packet Tracer lab (Appendix A) and would be repeated on site after each phase.

| # | Test | Expected result |
|-|------|------|
| V1 | Ping from STAFF to FINANCE | Fails; denied flow appears in the firewall log |
| V2 | Ping from GUEST to any 10.20.x.x address | Fails |
| V3 | Guest browses to an external website | Works, within the bandwidth limit |
| V4 | Connect a second DHCP server to a staff port | Its offers are dropped; clients still get addresses from the firewall |
| V5 | Send forged ARP replies from a staff PC | Packets dropped by ARP inspection; the poisoning fails |
| V6 | Plug a switch into an edge port | Port shuts down (BPDU guard) |
| V7 | Join NGE-Staff with a disabled account | Authentication rejected |
| V8 | Unplug the primary WAN cable during a call | Traffic moves to 4G within the probe interval; the call may drop and reconnect |
| V9 | Power off SW-48 | Customer support and the Wi-Fi in both halves stay online |
| V10 | Telnet to a switch; SSH from STAFF | Both refused; SSH from MGMT works |

# Conclusion

The Nordic Green Energy thesis documents a network that was typical of a small company in 2013 and is still typical of many today. It had working connectivity and a sensible 4G backup, but it was one flat network with deprecated Wi-Fi security, an open guest network, no voice priority, and two devices whose failure would stop the whole office. None of this was visible from the company's point of view, because the network worked.

The redesign keeps the company's existing switches, cabling and access points for as long as possible, answers the security questions the company itself asked, and removes most of the risk in two low-cost phases. The graph analysis shows the effect in numbers: the average share of staff still connected after any single failure rises from 72.5 % to 85 %, or 95.5 % with a second firewall.

The broader lessons for a cyber-networking course:

1. **Security is mostly logical topology.** The same cables can carry a flat network or six isolated zones.
2. **Availability is part of security.** For a call-centre business, a failed switch at 10:00 on a Monday is as serious as most attacks.
3. **Read sources critically.** Even a reviewed thesis contains a wrong statement about WPA2. Checking it against standards is part of the job.
4. **Design within the budget.** The most secure network nobody can afford protects nothing. Phasing is a security control.

## Future work

- Build the full lab in GNS3 or EVE-NG with real ArubaOS-Switch images to test the ProCurve configuration directly.
- Add Wi-Fi coverage and capacity modelling using the floor plan.
- Extend the graph model with link capacities to simulate 4G failover under load.
- Repeat the study on other published company networks, for example the UDLA thesis on the Akros network [16].

# References {-}

[1] M. Magnusson, *LAN and WLAN planning, deployment, and evaluation*, B.Sc. thesis, KTH Royal Institute of Technology, 2013, TRITA-ICT-EX-2013:27. <https://www.diva-portal.org/smash/get/diva2:605737/FULLTEXT01.pdf>

[2] Cisco Systems, *Campus LAN and Wireless LAN Solution Design Guide*, Cisco Validated Design. <https://www.cisco.com/c/en/us/td/docs/solutions/CVD/Campus/cisco-campus-lan-wlan-design-guide.html>

[3] Cisco Systems, *Enterprise Campus 3.0 Architecture: Overview and Framework*. <https://www.cisco.com/c/en/us/td/docs/solutions/Enterprise/Campus/campover.html>

[4] A. Andreyev, "Introducing data center fabric, the next-generation Facebook data center network," Engineering at Meta, 2014. <https://engineering.fb.com/2014/11/14/production-engineering/introducing-data-center-fabric-the-next-generation-facebook-data-center-network/>

[5] A. Singh et al., "Jupiter Rising: A Decade of Clos Topologies and Centralized Control in Google's Datacenter Network," ACM SIGCOMM, 2015. <https://research.google/pubs/pub43837/>

[6] LinkedIn Engineering, "Project Altair: The Evolution of LinkedIn's Data Center Network," 2016. <https://engineering.linkedin.com/blog/2016/03/project-altair--the-evolution-of-linkedins-data-center-network>

[7] Microsoft, "Hub-spoke network topology in Azure," Azure Architecture Center. <https://learn.microsoft.com/azure/architecture/networking/architecture/hub-spoke>

[8] MITRE, *ATT&CK Enterprise Matrix*. <https://attack.mitre.org/>

[9] IEEE, *IEEE 802.1X: Port-Based Network Access Control*.

[10] NIST, SP 800-153, *Guidelines for Securing Wireless Local Area Networks (WLANs)*, 2012.

[11] NIST, SP 800-41 Rev. 1, *Guidelines on Firewalls and Firewall Policy*, 2009.

[12] M. Beck and E. Tews, "Practical attacks against WEP and WPA," Proc. ACM WiSec, 2009.

[13] Wi-Fi Alliance, *Wi-Fi CERTIFIED WPA3*. <https://www.wi-fi.org/discover-wi-fi/security>

[14] B. Davie et al., RFC 3246, *An Expedited Forwarding PHB*, IETF, 2002.

[15] J. Babiarz, K. Chan, F. Baker, RFC 4594, *Configuration Guidelines for DiffServ Service Classes*, IETF, 2006.

[16] Universidad de las Américas, *Rediseño de la infraestructura de red de la empresa Akros*, thesis, 2014. <https://dspace.udla.edu.ec/bitstream/33000/2646/8/UDLA-EC-TIRT-2014-02.pdf>

# Appendix A: Lab configuration (Cisco IOS, Packet Tracer) {-}

The course lab rebuilds the redesign in Cisco Packet Tracer. A Cisco ISR router stands in for the firewall (router-on-a-stick with access lists), and a Catalyst 2960 stands in for each ProCurve switch. Some commands (for example IP SLA and ARP inspection) are not supported in every Packet Tracer version; leave out any command that is not.

## A.1 Core switch SW-48 {-}

```
hostname SW-48
!
vlan 10
 name STAFF
vlan 20
 name FINANCE
vlan 30
 name PRINT
vlan 40
 name GUEST
vlan 50
 name AV-IOT
vlan 99
 name MGMT
vlan 999
 name BLACKHOLE
!
! --- uplink bundle to SW-24 (LACP) ---
interface range GigabitEthernet0/1 - 2
 channel-group 1 mode active
interface Port-channel1
 switchport mode trunk
 switchport trunk native vlan 999
 switchport trunk allowed vlan 10,20,30,40,50,99
 switchport nonegotiate
!
! --- uplink to the firewall (FastEthernet0/24) ---
interface FastEthernet0/24
 switchport mode trunk
 switchport trunk native vlan 999
 switchport trunk allowed vlan 10,20,30,40,50,99
 switchport nonegotiate
!
! --- access points: trunk, AP management untagged in VLAN 99 ---
interface range FastEthernet0/21 - 22
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,40,99
 switchport nonegotiate
 spanning-tree portfast trunk
!
! --- finance desks ---
interface range FastEthernet0/1 - 8
 switchport mode access
 switchport access vlan 20
 switchport nonegotiate
 spanning-tree portfast
 spanning-tree bpduguard enable
 switchport port-security
 switchport port-security maximum 2
 switchport port-security violation restrict
 switchport port-security mac-address sticky
 storm-control broadcast level 5.00
!
! --- unused ports ---
interface range FastEthernet0/9 - 20
 switchport mode access
 switchport access vlan 999
 shutdown
!
! --- DHCP snooping and ARP inspection ---
ip dhcp snooping
ip dhcp snooping vlan 10,20,30,40,50
no ip dhcp snooping information option
ip arp inspection vlan 10,20,30,50
interface Port-channel1
 ip dhcp snooping trust
 ip arp inspection trust
interface FastEthernet0/24
 ip dhcp snooping trust
 ip arp inspection trust
!
! --- management ---
interface Vlan99
 ip address 10.20.99.11 255.255.255.224
ip default-gateway 10.20.99.1
ip domain-name nge.lab
crypto key generate rsa modulus 2048
ip ssh version 2
username netadmin privilege 15 secret <strong-password>
enable secret <strong-password>
service password-encryption
ip access-list standard MGMT-ONLY
 permit 10.20.99.0 0.0.0.31
line vty 0 15
 transport input ssh
 login local
 access-class MGMT-ONLY in
banner login ^Authorised access only. Activity is logged.^
logging host 10.20.99.10
ntp server 10.20.99.1
```

## A.2 Firewall stand-in FW-LAB (router-on-a-stick) {-}

```
hostname FW-LAB
!
interface GigabitEthernet0/0
 description WAN1 fixed line
 ip address 203.0.113.2 255.255.255.252
 ip nat outside
interface GigabitEthernet0/1
 description WAN2 4G router
 ip address 198.51.100.2 255.255.255.252
 ip nat outside
interface GigabitEthernet0/2
 description Trunk to SW-48
 no ip address
!
interface GigabitEthernet0/2.10
 encapsulation dot1Q 10
 ip address 10.20.10.1 255.255.255.0
 ip nat inside
 ip access-group STAFF-IN in
interface GigabitEthernet0/2.20
 encapsulation dot1Q 20
 ip address 10.20.20.1 255.255.255.192
 ip nat inside
 ip access-group FINANCE-IN in
interface GigabitEthernet0/2.30
 encapsulation dot1Q 30
 ip address 10.20.30.1 255.255.255.240
 ip access-group PRINT-IN in
interface GigabitEthernet0/2.40
 encapsulation dot1Q 40
 ip address 172.16.40.1 255.255.255.0
 ip nat inside
 ip access-group GUEST-IN in
interface GigabitEthernet0/2.50
 encapsulation dot1Q 50
 ip address 10.20.50.1 255.255.255.224
 ip access-group AV-IN in
interface GigabitEthernet0/2.99
 encapsulation dot1Q 99
 ip address 10.20.99.1 255.255.255.224
!
! --- DHCP (exclude gateways and static ranges) ---
ip dhcp excluded-address 10.20.10.1 10.20.10.19
ip dhcp excluded-address 10.20.20.1 10.20.20.9
ip dhcp excluded-address 172.16.40.1 172.16.40.9
ip dhcp pool STAFF
 network 10.20.10.0 255.255.255.0
 default-router 10.20.10.1
 dns-server 10.20.99.1
ip dhcp pool FINANCE
 network 10.20.20.0 255.255.255.192
 default-router 10.20.20.1
 dns-server 10.20.99.1
ip dhcp pool GUEST
 network 172.16.40.0 255.255.255.0
 default-router 172.16.40.1
 dns-server 9.9.9.9
 lease 0 4
!
! --- access lists (inbound on each VLAN) ---
ip access-list extended STAFF-IN
 permit udp any any eq bootps
 deny   ip 10.20.10.0 0.0.0.255 10.20.20.0 0.0.0.63
 deny   ip 10.20.10.0 0.0.0.255 10.20.99.0 0.0.0.31
 permit tcp 10.20.10.0 0.0.0.255 10.20.30.0 0.0.0.15 eq 9100
 permit tcp 10.20.10.0 0.0.0.255 10.20.30.0 0.0.0.15 eq 443
 deny   ip 10.20.10.0 0.0.0.255 10.20.30.0 0.0.0.15
 permit ip 10.20.10.0 0.0.0.255 any
ip access-list extended FINANCE-IN
 permit udp any any eq bootps
 deny   ip 10.20.20.0 0.0.0.63 10.20.10.0 0.0.0.255
 deny   ip 10.20.20.0 0.0.0.63 10.20.99.0 0.0.0.31
 permit ip 10.20.20.0 0.0.0.63 any
ip access-list extended GUEST-IN
 permit udp any any eq bootps
 deny   ip 172.16.40.0 0.0.0.255 10.0.0.0 0.255.255.255
 deny   ip 172.16.40.0 0.0.0.255 192.168.0.0 0.0.255.255
 permit udp 172.16.40.0 0.0.0.255 any eq domain
 permit tcp 172.16.40.0 0.0.0.255 any eq www
 permit tcp 172.16.40.0 0.0.0.255 any eq 443
 deny   ip any any
ip access-list extended PRINT-IN
 permit tcp 10.20.30.0 0.0.0.15 any established
 deny   ip any any
ip access-list extended AV-IN
 permit tcp 10.20.50.0 0.0.0.31 any established
 deny   ip 10.20.50.0 0.0.0.31 10.0.0.0 0.255.255.255
 permit tcp 10.20.50.0 0.0.0.31 any eq 443
 deny   ip any any
!
! --- NAT on whichever WAN is in use ---
ip access-list standard NAT-INSIDE
 permit 10.20.0.0 0.0.255.255
 permit 172.16.40.0 0.0.0.255
route-map NAT-WAN1 permit 10
 match ip address NAT-INSIDE
 match interface GigabitEthernet0/0
route-map NAT-WAN2 permit 10
 match ip address NAT-INSIDE
 match interface GigabitEthernet0/1
ip nat inside source route-map NAT-WAN1 interface GigabitEthernet0/0 overload
ip nat inside source route-map NAT-WAN2 interface GigabitEthernet0/1 overload
!
! --- automatic failover to 4G ---
ip sla 1
 icmp-echo 203.0.113.1 source-interface GigabitEthernet0/0
 frequency 10
ip sla schedule 1 life forever start-time now
track 1 ip sla 1 reachability
ip route 0.0.0.0 0.0.0.0 203.0.113.1 track 1
ip route 0.0.0.0 0.0.0.0 198.51.100.1 10
```

The WAN addresses use the IETF documentation ranges 203.0.113.0/24 and 198.51.100.0/24, which never appear on the real Internet.

# Appendix B: The same controls on the production HP ProCurve switches {-}

The production switches run HP ProCurve / ArubaOS-Switch software. The commands below show the equivalent configuration on SW-48. Syntax varies between models and firmware versions, so check each command against the switch's own manual before use.

```
hostname "SW-48"
vlan 10
   name "STAFF"
   tagged 21-22,47-48,trk1
vlan 20
   name "FINANCE"
   untagged 1-8
   tagged 21-22,47-48,trk1
vlan 30
   name "PRINT"
   tagged 47-48,trk1
vlan 40
   name "GUEST"
   tagged 21-22,47-48,trk1
vlan 99
   name "MGMT"
   ip address 10.20.99.11 255.255.255.224
   untagged 21-22
   tagged 47-48,trk1
vlan 50
   name "AV-IOT"
   tagged 47-48,trk1
vlan 999
   name "BLACKHOLE"
   untagged 9-20,23-44
trunk 45-46 trk1 lacp
dhcp-snooping
dhcp-snooping vlan 10 20 30 40 50
dhcp-snooping trust 47-48 trk1
arp-protect
arp-protect vlan 10 20 30 50
arp-protect trust 47-48 trk1
spanning-tree
spanning-tree 1-8 admin-edge-port
spanning-tree 1-8 bpdu-protection
interface 9-20,23-44
   disable
radius-server host 10.20.99.10 key "<shared-secret>"
aaa authentication port-access eap-radius
aaa port-access authenticator 1-8
aaa port-access authenticator active
no telnet-server
crypto key generate ssh rsa bits 2048
ip ssh
web-management ssl
no web-management plaintext
ip authorized-managers 10.20.99.0 255.255.255.224 access manager
qos type-of-service diff-services
logging 10.20.99.10
sntp server priority 1 10.20.99.1
```

| Control | Cisco IOS (lab) | HP ProCurve (production) |
|---|---|---|
| VLAN membership | `switchport access vlan 20` | `vlan 20` / `untagged 1-8` |
| Trunk | `switchport mode trunk` | `tagged` ports in each VLAN |
| Link aggregation | `channel-group 1 mode active` | `trunk 45-46 trk1 lacp` |
| DHCP snooping | `ip dhcp snooping` | `dhcp-snooping` |
| ARP inspection | `ip arp inspection vlan` | `arp-protect vlan` |
| Edge-port protection | `spanning-tree bpduguard enable` | `spanning-tree bpdu-protection` |
| 802.1X | `dot1x pae authenticator` | `aaa port-access authenticator` |
| Management access list | `access-class` on vty | `ip authorized-managers` |
