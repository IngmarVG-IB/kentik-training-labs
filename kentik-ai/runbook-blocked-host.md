# Blocked host: how far did it go?

## Purpose

Our DNS security blocked an inside host for looking up a known-bad domain. Find out what that host did before and after the block, whether anything left the network, and whether anyone else is doing the same. Answer for the security team.

## Inputs

- `host`: the inside address that was blocked. Required.
- `block_time`: when it was blocked, in UTC. Default: find it in the last hour.
- `window`: from 30 minutes before `block_time` until now.

## Operating principles

1. Read the network context first: the host's office, and which servers and databases matter.
2. Times in UTC. Data in MB.
3. If Infoblox data is connected, use it for the block itself: the domain, the policy and the time.
4. Say how sure you are (High, Medium or Low) and why.

## Steps

### 1. Outside: who did it talk to?

- Data Explorer, `Source IP/CIDR` = `host`, traffic leaving the site, over `window`.
- Group by `Destination IP/CIDR`, `Destination AS Name` and `Destination Port Number`.
- Check `Destination Threat-list Host`. A steady, small connection every minute or so is worth naming.

### 2. Inside: what did it touch?

- Group the host's inside traffic by `Destination IP/CIDR` and `Destination Port Number`.
- Many inside addresses on one port in a short time is a scan. Which ones answered?
- Did it reach any server or database named in the network context?

### 3. Did data move?

- Look for large transfers to or from the host, inside and out. How many MB, from where, to where?
- Name any destination outside by its owner.

### 4. Anyone else?

- Group all traffic to the destinations from step 1 by `Source IP/CIDR`. Is any other inside host talking to them?

## Judge

- **Contained**: the host talked to the bad destination and nothing else unusual.
- **Spreading**: it scanned or reached other inside hosts, or another host talks to the same destinations.
- **Leaking**: large transfers left the network after the host reached a server.

## Output

1. The verdict in one sentence: contained, spreading or leaking, with confidence.
2. A timeline in UTC: first bad contact, the block, then each thing it did.
3. Tables: outside destinations, inside hosts touched, data moved.
4. Other hosts involved.
5. What the security team should do first.
6. The queries you ran.

## Stop and hand it to a person

- Data is still leaving the network: tell the security team now, before you finish.
- A second host is involved: tell the security team, and run this runbook for that host too.
