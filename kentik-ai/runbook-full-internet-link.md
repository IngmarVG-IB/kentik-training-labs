# Full internet link

## Purpose

Users at a site say "the internet is slow". Find out whether the site's internet link is full, what fills it, who is behind it, and since when. Answer in a way the site's manager understands.

## Inputs

- `site`: the Kentik site the users are at. Required.
- `window`: the time to look at. Default: the last hour.
- `baseline`: a normal time to compare with. Default: the same hour a day earlier.

## Operating principles

1. Read the network context first: the site's devices, its internet links and their speeds, and the user ranges.
2. Times in UTC. Speeds in Mbps and as a percent of the link's speed.
3. Name things: the link by device and interface, the users by their office, the source by its owner.
4. Say how sure you are (High, Medium or Low) and why.

## Steps

### 1. Find the internet link

- Find the site's devices, and the interfaces described `Transit: <provider>, <speed>`.
- Take the link's speed from the network context. If it isn't there, use the interface's speed and say so.

### 2. How full does it run?

- Data Explorer, filtered to the site's device and its internet interface, over `window`.
- Metric: bits per second, in and out. Find the peaks: when they start, how long they last, how high they go.
- Work out each peak as a percent of the link's speed.

### 3. What fills it?

- For the busiest minutes, group the traffic coming in by `Source IP/CIDR`, `Source AS Number` and `Application`.
- Name the top three sources by owner (`Source AS Name`, `Source Public Cloud Provider`), not only by address.

### 4. Who is behind it?

- For the same minutes, group by `Destination IP/CIDR`. How many inside addresses pull the traffic?
- Match them to the user ranges in the network context: one person, a few, or the whole office?

### 5. Is it new?

- Run the same queries for `baseline`. Is this pattern there too?
- Look at the last 24 hours: does it come back at set times?

### 6. Is the link itself healthy?

- If NMS has the device, check the interface for errors and discards, and the device's CPU, over `window`.

## Judge

- **Full**: above 80% of the link's speed for five minutes or more.
- **Busy**: 60 to 80%, or full for less than five minutes.
- **Not the link**: below 60%. Then say so, and suggest where to look next: DNS, the application, or the user's own device.

## Output

1. The verdict in one sentence: full, busy or not the link, with the peak in Mbps and as a percent.
2. The link: device, interface, provider, speed.
3. A table of the top three sources: owner, address, application, Mbps at the peak.
4. Who pulls it: how many users, and which office.
5. When: the times it happens, and whether it comes back on a schedule.
6. Two or three options for the customer, plainly worded.
7. The queries you ran, so we can run them again.

## Stop and hand it to a person

- Any source or destination on a threat list: stop, and tell the security team (see the network context).
- The interface shows errors, or it went down: this is a link problem, not a traffic problem. Tell the network team and the provider.
- You can't find the site's internet link: say so, and ask which interface it is.
