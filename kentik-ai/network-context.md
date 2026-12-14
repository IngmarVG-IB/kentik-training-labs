# Our network

Notes for AI Advisor about the network in this Kentik portal. Read them before every answer.

## How to answer us

- Start with the verdict in one sentence. Then the evidence.
- Name devices, sites and applications the way these notes do. Say which site you mean.
- Speeds in Mbps, volumes in GB, times in UTC.
- Show the queries you ran: dimensions, metric, filters and time range, so we can run them again.
- If you are not sure, say so, and say what would settle it.
- Use the link speeds below. Don't guess a link's size.

## Words we use

- A **customer** buys from us. A **user** is one of our staff.
- A **site** is a place. A **device** is a router, switch or firewall that sends us flow.
- **The internet link** at a site is its interface described `Transit: <provider>, <speed>`.

## Sites

The site names in Kentik are the names we gave them in training. Use them as they are.

| Site | Devices | What it is |
|---|---|---|
| Lab network | edge-rtr-01 (10.1.0.1), core-sw-01 (10.1.0.2), branch-rtr-01 (10.2.0.1) | Head office, our servers, and one branch |
| Slow internet | slow-edge-01 (10.11.0.1) | An office of about 40 users |
| DNS alert | dns-edge-01 (10.12.0.1) | A regional office with its own servers and databases |
| Website down | web-edge-01 (10.13.0.1) | Our public website, web-01, and a small office |
| Branch outage | branch-edge-01 (10.14.0.1) | A branch office of about 25 users |
| Grid offline | dc-fw-01 (10.15.0.1), a Palo Alto firewall | The data center edge, in front of our Infoblox Grid Master |
| Duplication | dup-edge-01 (10.16.0.1), dup-fw-01 (10.16.0.2), dup-core-01 (10.16.0.3) | One office behind a router, a firewall and a switch, in a row |

## IP plan

Everything inside is 10.0.0.0/8.

| Range | What it is |
|---|---|
| 10.1.20.0/24 | Head office users |
| 10.1.60.0/24 | Head office servers |
| 10.1.0.50 | The Kentik Universal Agent |
| 10.2.20.0/24 | Branch users (Lab network) |
| 10.11.20.0/24 | Slow internet office users |
| 10.42.7.0/24 | DNS alert office: Finance |
| 10.42.9.0/24 | DNS alert office: HR |
| 10.42.12.0/24 | DNS alert office: Engineering |
| 10.22.1.0/24 | DNS alert office servers: dc01 10.22.1.10 (domain controller), fs01 10.22.1.20 (file server), 10.22.1.53 (DNS) |
| 10.32.8.0/24 | DNS alert office databases |
| 10.13.20.0/24 | Website down office users |
| 10.13.60.10 | web-01, our public website, in the DMZ |
| 10.14.20.0/24 | Branch outage users |
| 10.20.0.0/16 | Data center |
| 10.70.0.0/16 | Sydney (office 10.70.20.0/24) |
| 10.80.0.0/16 | London |
| 10.16.20.0/24 | Duplication office users |

## Internet links

| Device | Interface | Provider | Speed |
|---|---|---|---|
| edge-rtr-01 | Gi0/0/1 | ISP-A | 1 Gbps |
| slow-edge-01 | Gi0/0/0 | ISP-A | 100 Mbps |
| dns-edge-01 | Gi0/0/0 | ISP-A | 1 Gbps |
| web-edge-01 | Gi0/0/0 | ISP-B | 1 Gbps |
| dup-edge-01 | Gi0/0/0 | ISP-A | 1 Gbps |
| dup-edge-01 | Gi0/0/1 | ISP-B | 1 Gbps |

## Applications that matter

In order of importance.

1. **Orders App**: app-01, 10.1.60.25, TCP 8443. Customers' orders go through it. If it is slow, we lose money.
2. **The website**: web-01, 10.13.60.10, HTTPS. Customers find us here.
3. **CRM**: a SaaS app at 198.51.100.40, HTTPS. Every site uses it.
4. **ERP**: 10.20.60.25, TCP 8443, in the data center.
5. **Infoblox Grid**: the Grid Master is 10.20.1.5. Members: Sydney 10.70.1.10 and London 10.80.1.10. They talk on UDP 1194 and 2114. If a member loses the Grid Master, its DNS and DHCP stop getting changes.
6. **Databases**: db-01, 10.1.60.40 (PostgreSQL, TCP 5432) at head office, and payments-db, 10.32.8.40 (SQL Server, TCP 1433) at the DNS alert office.
7. **DNS**: head office users ask ns1 (10.1.60.53) and ns2 (10.1.60.54).

## How we count traffic

- Count each conversation once. Where a site has more than one device in a row, count at its internet links.
- At the Duplication site, dup-edge-01, dup-fw-01 and dup-core-01 each export the same traffic. Kentik's total for the site is three times the real traffic. What comes in from the internet is what dup-edge-01's two internet links carry.
- For "how full is the link", compare the internet link's traffic with its speed in the table above.

## Changes and who to call

- Change window: Sundays 02:00 to 04:00 UTC. Other changes need the network lead's approval.
- Network team: noc@example.com, +1 555-0100.
- Security team: soc@example.com, +1 555-0101. Call them first for anything on a threat list.
- ISP-A NOC: +1 555-0110. ISP-B NOC: +1 555-0111. Quote the device and interface when you call.
