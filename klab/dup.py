"""The Duplication site (Brian, Dec 14, 2026): three devices in a row, each exporting the same conversations.

An office's users reach the internet through dup-core-01 (a switch), dup-fw-01 (a firewall) and dup-edge-01 (the
router with the two internet links, to ISP-A and ISP-B). Every device exports what it saw, so Kentik keeps three
records of each conversation, each with that device's own interfaces, and a total over every device is about
three times what crossed the internet links. Lab 14 follows the course's duplication lesson: the student counts
the traffic once, at the edge, with the interface classification rule they wrote in the enrichment break (the
`Transit:` descriptions below are what it matches).

Nothing goes wrong here: the traffic is the same all day. Addresses are illustrative: 10.16 inside, the
documentation ranges outside, the same services the other sites use. ISP-A carries 203.0.113.0/24 and ISP-B
198.51.100.0/24, so each link has its own traffic to show under Provider.
"""
import random
from collections import OrderedDict
from typing import Dict, List

from .netflow import rec

NAME = "Duplication"
LAB = 14
ANSWER = ("Every conversation crosses dup-core-01, dup-fw-01 and dup-edge-01, and each exports it: three records, so "
          "the total over every device is three times the real traffic. Counted once, where it enters (Source "
          "Provider ISP-A and ISP-B, or Source Network Boundary External), about 400 Mbps comes in.")
EDGE, FW, CORE = "dup-edge-01", "dup-fw-01", "dup-core-01"
G = 1000000000
ISP_A, ISP_B, EDGE_IN = 1, 2, 3         # dup-edge-01's two internet links and its link to the firewall

# name -> ip, kind, ifs {ifIndex: (name, speed, description)}, in path order from the internet inwards.
DEVICES = OrderedDict([
    (EDGE, {"ip": "10.16.0.1", "kind": "router",
            "ifs": OrderedDict([(ISP_A, ("GigabitEthernet0/0/0", 1 * G, "Transit: ISP-A, 1 Gbps")),
                                (ISP_B, ("GigabitEthernet0/0/1", 1 * G, "Transit: ISP-B, 1 Gbps")),
                                (EDGE_IN, ("GigabitEthernet0/0/2", 10 * G, "Core: to dup-fw-01"))])}),
    (FW, {"ip": "10.16.0.2", "kind": "firewall",
          "ifs": OrderedDict([(1, ("GigabitEthernet0/0", 10 * G, "Core: inside, to dup-core-01")),
                              (2, ("GigabitEthernet0/1", 10 * G, "Core: outside, to dup-edge-01"))])}),
    (CORE, {"ip": "10.16.0.3", "kind": "switch",
            "ifs": OrderedDict([(1, ("Ethernet1/1", 1 * G, "Users: office floor")),
                                (49, ("Ethernet1/49", 10 * G, "Core: uplink to dup-fw-01"))])}),
])

USERS = ["10.16.20.%d" % o for o in sorted(random.Random("dup").sample(range(10, 250), 30))]

# (label, address, port, protocol, weight, bytes up, bytes down, the ISP link it leaves by). Bytes are for one
# second of a typical conversation; SCALE and RATE make the two links carry about 400 Mbps in, 140 Mbps out.
SERVICES = [
    ("video calls", "203.0.113.21", 443, 6, 10, 400000, 2400000, ISP_A),
    ("web", "203.0.113.11", 443, 6, 30, 20000, 450000, ISP_A),
    ("CRM app", "198.51.100.40", 443, 6, 20, 30000, 320000, ISP_B),
    ("DNS resolver", "198.51.100.55", 53, 17, 30, 70, 140, ISP_B),
    ("file sync", "198.51.100.80", 443, 6, 8, 1500000, 600000, ISP_B),
]
RATE = 10.0          # conversations a second
SCALE = 10.0
IN_BPS = 400 * 1000000      # what the ISPs bill for, about: the ticket quotes it


def path(isp: int):
    """[(device, in ifIndex, out ifIndex)] from a user to the internet. The reply crosses them the other way."""
    return [(CORE, 1, 49), (FW, 1, 2), (EDGE, EDGE_IN, isp)]


def _pick(rng: random.Random):
    r = rng.random() * sum(s[4] for s in SERVICES)
    for s in SERVICES:
        r -= s[4]
        if r < 0:
            return s
    return SERVICES[-1]


def generate(interval: float, now: float, rng: random.Random) -> "OrderedDict[str, List[Dict]]":
    """One tick: each conversation once per device on its path, the same addresses, ports and bytes every time."""
    out = OrderedDict((d, []) for d in DEVICES)
    x = RATE * interval
    n = int(x) + (1 if rng.random() < x - int(x) else 0)
    for _ in range(n):
        _, ip, port, proto, _, up, down, isp = _pick(rng)
        k = rng.uniform(0.4, 1.6) * SCALE
        client, sport = rng.choice(USERS), rng.randint(49152, 65535)
        up, down = int(up * k), int(down * k)
        flags = 0x1B if proto == 6 else 0
        for dev, a, b in path(isp):
            out[dev].append(rec(client, ip, sport, port, proto, flags, a, b, max(1, up // 300), up, now - 1.0, now))
            if down:
                out[dev].append(rec(ip, client, port, sport, proto, flags, b, a, max(1, down // 1250), down,
                                    now - 1.0, now))
    return out
