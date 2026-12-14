# Traffic surge on a server

## Purpose

An alert says traffic to one of our servers is far above normal. Decide quickly whether it is an attack or a busy day, how big it is, and what it is doing to the server and the link. This runbook is assigned to the alert policy for our public website, web-01.

## Inputs

- `target`: the server's address. Default: the address in the alert.
- `window`: from five minutes before the alert started until now.
- `baseline`: the same time a day earlier.

## Operating principles

1. Read the network context first: what the server is, its site, and the site's internet link and speed.
2. Times in UTC. Traffic in Mbps and packets per second.
3. Decide on evidence. Every point in the verdict needs a query behind it.
4. Say how sure you are (High, Medium or Low) and why.

## Steps

### 1. How big is it?

- Data Explorer, `Destination IP/CIDR` = `target`, over `window`. Metrics: bits per second and packets per second.
- Compare with `baseline`. How many times normal is it, and when did it start?

### 2. What kind of traffic?

- Group the traffic to `target` by `Protocol`, `Source Port Number` and `Destination Port Number`.
- A web server normally gets TCP to 443. Note anything else, and how much of the total it is.

### 3. Who sends it?

- Group by `Source IP/CIDR`: how many different sources? A few, hundreds, thousands?
- Group by `Source AS Number` and `Source Country`. Is it spread across the world, or from one network?
- Check `Source Threat-list Host`.

### 4. Does the server answer?

- Look at traffic from `target` back to the sources. Does it reply? A server under a flood often goes quiet.

### 5. What does it do to the link?

- Find the site's internet link in the network context. How full is it during the surge, as a percent of its speed?

## Judge

It is probably **an attack** when most of these are true:

- One kind of packet makes up most of the surge (for example UDP from one source port).
- Many sources, each sending a little.
- The traffic isn't what the server serves (UDP to a web server).
- The server stops answering, or the link fills.

It is probably **a busy day** when the traffic is the server's normal kind (TCP 443), from many real users, and the server answers.

## Output

1. The verdict in one sentence: attack or busy day, with confidence.
2. Size: Mbps and packets per second at the peak, and how many times normal.
3. Signature: protocol, ports, number of sources, top networks and countries.
4. Impact: does the server answer, and how full is the link?
5. Next steps, in order, and who does each.
6. The queries you ran.

## Stop and hand it to a person

- An attack that fills the internet link: call the provider's NOC now (see the network context). Our side can't fix a full link.
- Traffic from a threat list: tell the security team.
- Not sure after these steps: say what you found and hand it to the network team.
