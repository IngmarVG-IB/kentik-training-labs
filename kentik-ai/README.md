# Teach AI Advisor your network

What students paste into their Kentik portal in the course's "Teach AI Advisor" lab break (tiles `ai-context` and `ai-runbook` in `klab/catalog.py`, which reads these files). The course and the lab site show each file in a box with a Copy button, so nobody copies from a terminal.

| File | Goes in | What it does |
|---|---|---|
| `network-context.md` | Custom network context (Organization Settings, Kentik AI) | What AI Advisor reads before every answer: how we like answers, our words, sites, IP plan, internet links and speeds, the applications that matter, how to count traffic once, and who to call |
| `runbook-full-internet-link.md` | A runbook (Organization Settings, Kentik AI, Runbooks) | Users at a site say the internet is slow: is the link full, with what, for whom, since when |
| `runbook-traffic-surge.md` | A runbook, assigned to the alerting lab's alert policy | An alert on web-01: attack or busy day, how big, and what it does to the server and link |
| `runbook-blocked-host.md` | A runbook (optional) | DNS security blocked an inside host: how far did it go |

Everything here describes the labs' made-up network (`klab/site.py`, `klab/sites.py`): change these files when an address, a link or a site changes. They mustn't give away a lab still to come: nothing about the Branch outage site's links (case 4), and nothing that says what's normal for db-01 (the cold case).

The network context is about 5,000 characters; Kentik allows up to 100K (kb.kentik.com, AI Advisor, updated Nov 10, 2026). Runbooks follow the six parts the course teaches (purpose, inputs, steps, judge, output, stop), in the layout of a runbook Brian shared from Kentik.
