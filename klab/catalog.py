"""The lab site's catalog: what each tile and lab page shows (python3 lab.py ui).

labs.py owns the tickets, the customer's answers, the hints, the faults and the checks. This file adds
what the site needs around them: the tracks, how long a lab takes, what it practices, its steps, what
success looks like, what the portal needs before it starts, what it adds to the portal (so a reset can
take it out again), and the answer for the instructor.

The steps came from the course (kentik-training: public/js/lessons/d1-day-one.js and d2-day-two.js),
where the labs lived until Nov 20, 2026, when Brian moved them out so the course and the labs can change
on their own. The course now pauses at each lab and sends the room here.

Like the tickets, nothing a student reads before asking for a hint may give the fault away: not the
tile, not the steps, not what to look for. tests/test_site.py checks it with the words the ticket test
uses. The instructor's answers are served only by /api/answer, never with the catalog.
"""
import io
import os
from typing import Dict, List, Optional

from . import labs

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(os.path.dirname(HERE), "kentik-ai")      # what the AI Advisor labs paste into the portal


def _doc(name):
    # type: (str) -> str
    """A Markdown file from kentik-ai/, for a step that pastes a whole document: {"portal": True, "doc": name,
    "cmd": _doc(name)}. The course and the site show it in a box that scrolls, with one Copy button for all of it."""
    with io.open(os.path.join(DOCS, name), encoding="utf-8") as f:
        return f.read().strip() + "\n"

TRACKS = [   # type: List[Dict]
    {"id": "setup", "title": "Get set up", "sub": "Once, at the start: your host, your agent and your portal."},
    {"id": "flow", "title": "Get flow into Kentik", "sub": "Something in the setup is wrong. Find it and fix it."},
    {"id": "explore", "title": "Ask the data", "sub": "Data Explorer and AI Advisor on your own traffic."},
    {"id": "cases", "title": "Cases", "sub": "The setup is fine. The answer is in the traffic."},
    {"id": "platform", "title": "Beyond flow", "sub": "Alerting, NMS and synthetics."},
]

# Each lab: id (the page's address), track, engine (the lab.py lab it starts, 0 for a healthy network,
# None for none), replay (it starts a lab you've done before, so its pages may name that lab's answer),
# label and title (an engine lab's title comes from labs.py), art (the tile's drawing in ui/art.js),
# time in minutes, level, course (the lesson that sends the room here), line (the tile's one line),
# goal, find (what to find out), steps (text, or {"cmd", "text"}), look, stuck, key (the takeaway),
# needs and adds (the portal before and after: what a reset takes out), answer (instructor only), and tour (the
# instructor drives it on the big screen: the page shows no commands, questions or hints), guided (its steps
# lead the way and lab.py fix makes the change: no customer questions), by_up (the host's first lab.py up opens it:
# nobody types its start), and portal_only (every step is in the
# portal: like a tour, the page shows no commands, questions or hints). A step {"portal": True, "cmd": …} is a
# value to paste into the portal; with "doc" (a file in kentik-ai/) it is a whole document to paste.
# The course's test site for the synthetics lab (Brian's VM running briandav22/site_for_synth, Dec 14, 2026).
# A real public address, by Brian's choice: a test needs a target that answers on the internet.
SYNTH_URL = "https://146-190-126-97.sslip.io/"
SYNTH_DNS = "146.190.126.97"                 # the same VM answers DNS for one name
SYNTH_NAME = "track.snailmail.example"

LABS = [     # type: List[Dict]
    # ---------------------------------------------------------------- get set up
    {"id": "setup", "track": "setup", "engine": None, "label": "Setup", "title": "Set up your host", "art": "setup",
     "time": 20, "level": "Start here", "course": "get-connected",
     "line": "Your own portal, and the Universal Agent on your Linux host talking to it.",
     "goal": "Make your own portal, then get a running, authorized Universal Agent onto your Linux host.",
     "find": ["Does the agent install and start on this host?", "Does your portal see the agent?",
              "Is something listening for flow on UDP 9995?"],
     "steps": [
         "Make your portal at **kentik.com/get-started**. Sign up as your email with **+sesummit** before the @: "
         "`you+sesummit@infoblox.com`.",
         "In Launchpad, open **linux-server-gns3**, then its terminal.",
         {"cmd": "git clone https://github.com/briandav22/kentik-training-labs.git && cd kentik-training-labs",
          "text": "Download the training labs."},
         {"cmd": "sudo bash install-agent.sh", "text": "Copy the **Universal Agent** install command from your portal. "
          "Run this and paste it when asked: it runs the installer and finishes the job on these older hosts."},
         "Authorize the agent in your portal, then turn on its **Flow Proxy**, **SNMP**, **SNMP Trap Receiver** and "
         "**Syslog Server** capabilities.",
         {"cmd": "sudo ss -ulnp | grep 9995", "text": "Check that something now listens for flow on UDP 9995."},
     ],
     "look": "Your agent authorized in your portal with its four capabilities on, the training labs on your host, and "
             "one line from ss showing a program on UDP 9995.",
     "stuck": "Still failing? Keep the error on screen and ask your instructor. Running the script again is safe. "
              "To start over, `sudo bash install-agent.sh --remove` takes the agent off again.",
     "key": "This is what a customer does on day one: an agent inside their network, calling out to Kentik.",
     "needs": [], "adds": ["agent"],
     "answer": "Nothing to find: a setup. The agent install command carries each student's own account details, "
               "so nobody should paste it into chat or share a screen with it visible. On the older Launchpad hosts "
               "(Ubuntu 14.04, upstart instead of systemd) Kentik's installer fails at its last step; install-agent.sh "
               "runs it, adds an upstart job for the agent, removes the leftover systemd unit and starts the agent. "
               "A student who installed from the wrong portal runs sudo bash install-agent.sh --remove (it asks "
               "first), deletes the old agent from that portal, then installs again. "
               "Kentik SE team: confirm the sign-up address takes a +tag, and the four capabilities' names."},
    # Brian, Dec 7, 2026: onboard a few devices by hand before the script does the rest, as a customer would:
    # an SNMP discovery of three addresses finds the lab network's three devices, then each gets its flow IP.
    {"id": "onboard", "track": "setup", "engine": None, "label": "Setup", "title": "Onboard devices", "art": "onboard",
     "time": 20, "level": "Start here", "course": "get-connected",
     "line": "Find three devices with an SNMP discovery, add them to your portal, and give each its flow IP.",
     "goal": "Add the lab network's three devices to your portal by hand, the way a customer adds their first ones.",
     "find": ["Which devices answer at 10.1.0.1, 10.1.0.2 and 10.2.0.1?",
              "What does a device need before Kentik takes its flow?",
              "Does each device show up with both SNMP and flow?"],
     "steps": [
         {"cmd": "sudo python3 lab.py up --no-portal", "text": "Start the lab network. Nothing goes into your portal "
          "yet: you add the first three devices yourself."},
         # Brian, Dec 11, 2026: say where each thing is in the portal (his wording, tidied), with links.
         "In your portal, open the [credential vault](https://portal.kentik.com/v4/settings/credentials) and choose "
         "**Add Credential**. Name it `klab`, choose **SNMP v2 Community String** as the **Type**, and set the "
         "community to `public`.",
         {"portal": True, "cmd": "10.1.0.1,10.1.0.2,10.2.0.1",
          "shot": {"src": "shots/onboard-discovery.png", "alt": "Setup NMS, step 2: the three addresses in IP Range, "
                   "the klab credential, and the Universal Agent as the Collection Agent"},
          "text": "Open [Devices](https://portal.kentik.com/v4/infrastructure/devices), choose **Add Device**, then "
          "**Add NMS Device**. Paste these addresses into **IP Range**, pick `klab` under **Credentials** and your "
          "Universal Agent as the **Collection Agent**, then **Start Discovery**. Three devices should answer: import "
          "them and keep their names (edge-rtr-01, core-sw-01, branch-rtr-01)."},
         "Edit each device it found. Set its **Sending IP** to the same address as its SNMP IP, and choose the "
         "**Free Flowpak Plan** as its plan.",
     ],
     "look": "Three devices in your portal, each with SNMP, its sending IP and the Free Flowpak Plan.",
     "stuck": "Discovery found nothing? Check the community is `public` and the agent's SNMP capability is on. "
              "`python3 lab.py status` says whether the devices answer SNMP. Anything else: ask your instructor.",
     "key": "Discovery finds a device by asking it over SNMP. Flow needs one more thing: the address its flow comes "
            "from.",
     "needs": ["agent"], "adds": ["manual"],
     "answer": "lab.py up --no-portal starts all eleven devices without touching the portal. The first up on a host "
               "also opens lab 2, quietly: edge-rtr-01 will show no flow once it's added. Don't explain it; that's "
               "lab 2, after the enrichment break. The three to discover are the lab network: edge-rtr-01 (10.1.0.1), core-sw-01 (10.1.0.2) and branch-rtr-01 (10.2.0.1). Each "
               "answers SNMP v2c with community public on its own address, and sends flow from that same address, "
               "so the flow IP is the address it was found at. Keeping the names matters: the next step, lab.py up, "
               "skips devices already there by name (or by flow IP). Collect anyone whose discovery found nothing: "
               "usually the agent's SNMP capability is off, or the host's own snmpd held UDP 161 (lab.py up moves "
               "it; status says so). Brian confirmed the portal path on Dec 11, 2026: the credential vault (Add "
               "Credential, SNMP v2 Community String), Devices, Add Device, Add NMS Device (Setup NMS: IP Range, "
               "Credentials, Collection Agent, Start Discovery), then each device's Sending IP and plan. The links are "
               "the US portal; EU students use portal.kentik.eu. Kentik SE team: confirm that discovered devices "
               "take the device's sysName."},
    {"id": "start", "track": "setup", "engine": None, "label": "Setup", "title": "Onboard the rest of the labs",
     "art": "start", "time": 10, "level": "Start here", "course": "get-connected",
     "line": "Seven sites and the other sites' devices, added to your portal by one command.",
     "goal": "Save your portal's details on your host, and let the labs add the rest of the customer to your portal.",
     "find": ["Which sites and devices did it add?", "Is every device sending?",
              "How long does a new portal take to show traffic?"],
     "steps": [
         "Before you run anything, gather three things from your portal. Your email: open your [User Profile]"
         "(https://portal.kentik.com/v4/profile/general); **General** shows the email you sign in with.",
         {"text": "Your API token: on the same page, open the **Authentication** tab and use **Copy** next to "
          "**API Token**. It works like a password, so keep it off screen and out of chat.",
          "shot": {"src": "shots/start-token.png", "alt": "User Profile, Authentication tab: the API Token row with "
                   "its Copy button."}},
         {"text": "Your agent's ID: open [Universal Agents](https://portal.kentik.com/v4/settings/universal-agents) "
          "and click your agent. **Agent Details** opens at the side; the number by **Agent ID** is the one you need.",
          "shot": {"src": "shots/start-agent-id.png", "alt": "Settings, Universal Agents: the Agent Details panel, "
                   "with an arrow at the Agent ID."}},
         {"cmd": "python3 lab.py portal set", "text": "Paste them in as it asks: your email, your API token, the "
          "region (`us`), your Agent ID, and `klab` for the SNMP credential. Every new terminal gets them as "
          "environment variables."},
         {"cmd": "sudo python3 lab.py up", "text": "Add the rest: seven sites and eight more devices. Your three devices "
          "stay as you made them."},
         "In your portal, put your three devices in the site **Lab network**.",
         {"cmd": "python3 lab.py status", "text": "See the sites and their devices. Leave it running: a new portal "
          "takes 15 to 20 minutes to show traffic."},
     ],
     "look": "lab.py up ends with \"Checked: all 11 devices and 7 sites are in your portal\", your three devices are "
             "in Lab network, and status lists every device sending.",
     "stuck": "Kentik didn't take your details? Check them with python3 lab.py portal. Anything else: keep the message "
              "on screen and ask your instructor. Running up again is safe.",
     "key": "Three devices by hand, the rest by one command: the API does what you just did, for as many devices as "
            "a customer has.",
     "needs": ["agent", "manual"], "adds": ["devices"],
     "answer": "lab.py up adds seven sites and the other sites' eight devices through the Kentik API, only what's missing: the "
               "three devices added by hand are there already (found by name, or by flow IP), so it leaves them "
               "alone, and the student puts them in Lab network. With an agent ID and an SNMP credential's name it "
               "also sets up NMS for the devices it adds. They go on the portal's Free Flowpak Plan: other plans can "
               "refuse flow devices. Collect anyone whose up didn't end with Checked: a token without write access, "
               "a portal with no Free Flowpak Plan, or a portal that isn't ready yet. Kentik SE team: confirm in a "
               "trial portal that the API adds the devices (site types, hyphens in device names)."},
    {"id": "portal", "track": "setup", "engine": None, "label": "Setup", "title": "Connect your portal", "art": "portal",
     "time": 5, "level": "Start here", "course": "get-connected", "page": "portal",
     "line": "Your portal's email and API token, so the labs can add their sites and devices.",
     "goal": "Give the lab site your portal's email and API token.",
     "find": [], "steps": [], "look": "", "stuck": "", "key": "", "needs": [], "adds": [], "answer": ""},

    # ---------------------------------------------------------------- get flow into Kentik
    # A tour (Brian, Dec 11, 2026): the instructor shares their screen and shows the room around, so its page
    # has the ticket and the steps but nothing to run, ask or hint: no side column.
    {"id": "lab-1", "track": "flow", "engine": 1, "tour": True, "label": "Lab 1", "art": "first-look",
     "time": 20, "level": "Start here", "course": "enrich-flow",
     "line": "Your portal has data now. A tour with your instructor: your devices, then Data Explorer.",
     "goal": "With your instructor, check your devices are in and sending, then see your traffic by site, by "
             "application and by device.",
     "find": ["Are all eleven of your devices in your portal?", "Which of them are sending traffic?",
              "What does your traffic look like by site, by application and by device?"],
     "steps": [
         "Follow along with your instructor: you go through this one together, on the big screen.",
         "In your portal, open the list of devices. Are all eleven there? Which ones are sending traffic? Note any "
         "that aren't: you'll come back to them.",
         "In **Data Explorer**, show the last hour grouped by site. How is the traffic split between sites?",
         "Now group by application. What is the network carrying?",
         "Now group by device. Which devices carry the most?",
     ],
     "look": "Your eleven devices, all but one sending, and the last hour by site, by application and by device.",
     "stuck": "No traffic yet? A new portal takes 15 to 20 minutes. Lost? Follow your instructor's screen.",
     "key": "One set of flow, three questions: group by site, by application or by device. The site isn't in the "
            "flow record: Kentik adds it from the device.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "Nothing is wrong: this is an instructor-led tour (Brian, Dec 7, 2026). Drive it on the big screen "
               "and let the room follow. 1. The devices list: all eleven, three added by hand and the rest by "
               "lab.py up. Lab network (edge-rtr-01 10.1.0.1, core-sw-01 10.1.0.2, branch-rtr-01 10.2.0.1), Slow "
               "internet (slow-edge-01 10.11.0.1), DNS alert (dns-edge-01 10.12.0.1), Website down (web-edge-01 "
               "10.13.0.1), Branch outage (branch-edge-01 10.14.0.1), Grid offline (dc-fw-01 10.15.0.1, a Palo "
               "Alto firewall) and Duplication (dup-edge-01 10.16.0.1, dup-fw-01 10.16.0.2, dup-core-01 "
               "10.16.0.3). Show which are sending flow: all but edge-rtr-01, which has sent to the wrong port since the first "
               "lab.py up (that's lab 2; just say we'll come back to it). 2. Data "
               "Explorer, last hour, group by site: seven sites, each from its devices. 3. Group by application: "
               "web, DNS and the rest. 4. Group by device: the three Lab network devices see much of the same "
               "traffic, which comes back on day 1. Point out the time range, the units and the table under the "
               "chart as you go. Each site's trouble runs ten minutes in every thirty: don't explain it yet, those "
               "are the cases. Kentik SE team: confirm the devices list's name and how it shows a device sending, "
               "and the dimension names for site and application in Data Explorer."},
    # Brian, Dec 7, 2026: "Let's do some enrichment". Students build a custom dimension and two custom applications
    # in their portal's Settings (Custom Dimensions, Custom Applications) from the lab network's own servers.
    {"id": "enrich", "track": "flow", "engine": None, "label": "Enrichment", "title": "Let's do some enrichment",
     "art": "enrich", "time": 20, "level": "Easy", "course": "enrich-why",
     "line": "Name your servers and your apps, then watch the names appear on your traffic.",
     "goal": "Build a custom dimension, Network Assets, and three custom applications, CRM, Orders App and Infoblox "
             "Grid, then see them in Data Explorer.",
     "find": ["Which of your servers are DNS servers, databases and app servers?", "What hides inside https?",
              "What does a name add that an address doesn't?"],
     "steps": [
         "In your portal's **Settings**, open **Custom Dimensions** and add one called **Network Assets**.",
         {"portal": True, "cmd": "10.1.60.53,10.1.60.54", "text": "Add a value **DNS Servers** that matches these addresses, as "
          "source or destination."},
         {"portal": True, "cmd": "10.1.60.40,10.32.8.40", "text": "Add **Databases** for these."},
         {"portal": True, "cmd": "10.1.60.25", "text": "Add **App Servers** for this one."},
         {"portal": True, "cmd": "198.51.100.40", "text": "In **Settings**, open **Custom Applications** and add **CRM**: TCP port "
          "443 to this address."},
         {"portal": True, "cmd": "10.1.60.25", "text": "Add **Orders App**: TCP port 8443 to this one."},
         {"portal": True, "cmd": "10.20.1.5,10.70.1.10,10.80.1.10", "text": "Add **Infoblox Grid**: UDP ports 1194 "
          "and 2114 to or from these, the Grid Master and its two members."},
         "Give it five minutes: only new flow gets the names. Then in **Data Explorer**, group the last 15 minutes "
         "by **Network Assets**, then by **Application**.",
     ],
     "look": "Traffic grouped by DNS Servers, Databases and App Servers, and CRM, Orders App and Infoblox Grid in "
             "the application list, where lab 1 showed only https and port numbers.",
     "stuck": "No names yet? They only go on flow that arrives after you save, so wait a few minutes and set the "
              "time range to the last 15 minutes. Still nothing? Check each address against the step.",
     "key": "The router sends addresses and ports. You add the names, once, and every new flow carries them.",
     "needs": ["agent", "devices"], "adds": ["custom-dimension", "custom-apps"],
     "answer": "Network Assets: DNS Servers = ns1 10.1.60.53 and ns2 10.1.60.54 (the Lab network's own, which users "
               "query on UDP 53); Databases = db-01 10.1.60.40 (Lab network) and payments-db 10.32.8.40 (DNS alert "
               "site); App Servers = app-01 10.1.60.25. Custom applications: CRM = TCP 443 to 198.51.100.40 "
               "(every site's CRM); Orders App = TCP 8443 to app-01, which showed as a bare port before; Infoblox Grid = "
               "UDP 1194 and 2114 to or from the Grid Master 10.20.1.5 and the members 10.70.1.10 and 10.80.1.10 "
               "(the Grid offline site, used again in the grid lab). The "
               "Databases label pays off in Case 2: the laptop tries payments-db at 10.32.8.40. Names apply to new flow "
               "only, so leave five minutes before Data Explorer. Kentik SE team: confirm the custom dimension "
               "name rule (Kentik may want a c_ prefix), that a populator can match source or destination, that a "
               "custom application takes a protocol, port and addresses, and that both apply only to new flow."},
    # Brian, Dec 14, 2026: interface classification, the second half of the enrichment break. Every internet link in
    # the labs is described "Transit: <provider>, <speed>", so one regex rule marks them all and names the provider;
    # lab 14 (Duplication) counts traffic with it. From kb.kentik.com's Interface Classification page (updated Oct
    # 30, 2025), as Brian pasted it.
    {"id": "classify", "track": "flow", "engine": None, "label": "Enrichment", "title": "Classify your interfaces",
     "art": "classify", "time": 10, "level": "Easy", "course": "enrich-why",
     "line": "Mark which interfaces face the internet, and who is on the other end.",
     "goal": "Every internet link here is described like `Transit: ISP-A, 1 Gbps`. Write two rules: those links "
             "as Transit, named for their provider, and everything else as Backbone.",
     "find": ["Which of your interfaces face the internet?", "Who is the provider on each one?",
              "What can a rule match on?"],
     "steps": [
         {"portal": True, "cmd": "^Transit: ([^,]+)", "text": "In **Settings**, open **Interface Classification** and "
          "click **Add Rule**. Under **IF**, choose **Interface Description**, **matches regex**, and paste this."},
         {"portal": True, "cmd": "$1", "text": "Under **THEN**, choose **Transit** and leave Network Boundary on "
          "**Auto**. Paste this as the **Provider**: what the brackets caught."},
         "Click **Test Rule** to see which interfaces it catches, then **Add Rule**.",
         {"portal": True, "cmd": ".*", "text": "Add a second rule under it, for every other description: "
          "**Backbone**. The first rule that matches wins."},
         "Watch the **Classified Devices** ring, and click a device to see its interfaces' labels.",
     ],
     "look": "Two rules; six internet links on five devices marked Transit, with ISP-A or ISP-B as their provider; "
             "every other interface Backbone; the ring at 100%.",
     "stuck": "The rule catches nothing? In **Settings**, **Interfaces**, check the lab devices' interfaces have "
              "descriptions. No descriptions means they aren't polled over SNMP yet: ask your instructor.",
     "key": "One naming scheme, one rule: every internet link is marked, and named for its provider.",
     "needs": ["agent", "devices"], "adds": ["interface-rules"],
     "answer": "Rule 1: Interface Description matches regex ^Transit: ([^,]+), Transit, boundary Auto (External), "
               "Provider $1. It catches six links on five devices: edge-rtr-01 Gi0/0/1 (ISP-A), slow-edge-01 and "
               "dns-edge-01 Gi0/0/0 (ISP-A), web-edge-01 Gi0/0/0 (ISP-B), and dup-edge-01 Gi0/0/0 (ISP-A) and "
               "Gi0/0/1 (ISP-B). Rule 2: Interface Description matches regex .*, Backbone (Internal): everything "
               "else. Every lab interface also has an address (the internet links 192.0.2.x, the rest 172.16.x), "
               "in case the portal leaves out interfaces with none. Provider is looked up when a query runs, so it "
               "shows at once, on old flow too; Network Boundary and Connectivity Type go into Kentik's devices "
               "database, updated every three hours, and only flow that arrives after that carries them. Do this "
               "break well before lab 14. Kentik SE team: confirm the lab devices' interfaces show their "
               "descriptions in Settings, Interfaces when polled through the Universal Agent; whether Exclude "
               "interfaces with no IP Address is on by default; how long Network Boundary takes to reach Data "
               "Explorer; and that Backbone's Auto boundary is Internal."},
    # Guided from the page (Brian, Dec 11, 2026): one device, one tcpdump, and lab.py fix has the customer fix it.
    # No customer questions on its page.
    # Brian, Dec 14, 2026: no start 2. The host's first lab.py up opens it, so edge-rtr-01 has shown no flow since
    # it was added; the class diagnoses it here.
    {"id": "lab-2", "track": "flow", "engine": 2, "guided": True, "by_up": True, "label": "Lab 2", "art": "still-nothing",
     "time": 10, "level": "Easy", "course": "lab-still-nothing",
     "line": "SNMP works, the flow IP is set, and still no flow.",
     "goal": "You're onboarding the customer's devices into Kentik. One answers SNMP and has its flow IP set, but "
             "shows no flow. Find out why, and get it fixed.",
     "find": ["Is edge-rtr-01's flow arriving at this host?", "Where is it going: which address and port?",
              "Does that match where the Universal Agent listens?"],
     "steps": [
         "Look at [edge-rtr-01](https://portal.kentik.com/v4/infrastructure/devices/edge-rtr-01) in your portal. "
         "It answers SNMP and its flow IP is `10.1.0.1`, but no flow shows.",
         {"cmd": "sudo tcpdump -i any -n host 10.1.0.1", "text": "Watch what edge-rtr-01 sends to this host. On each "
          "line, read where it's going: the address and port after the arrow. Ctrl+C stops it."},
         "Compare that with where the Universal Agent listens for flow: UDP `9995`.",
         {"cmd": "sudo python3 lab.py fix", "text": "Found it? Have the customer fix it."},
         {"cmd": "sudo python3 lab.py check", "text": "Check your work. A few minutes later, edge-rtr-01's flow shows "
          "in your portal."},
     ],
     "look": "Check says edge-rtr-01 sends where something is listening, and its flow shows in your portal.",
     "stuck": "Take a hint: they get more specific each time. Is edge-rtr-01 sending fine already? Then this lab "
              "was closed on your host: sudo python3 lab.py start 2 opens it again.",
     "key": "Don't take anyone's word for it. Look at the packets.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "edge-rtr-01 sends its flow to UDP 2055; the Universal Agent listens on 9995, so nothing picks it up. "
               "It has since the host's first lab.py up, which opens this lab (a later start of any other lab, or "
               "start 0, puts it right). "
               "tcpdump shows 10.1.0.1 > 127.0.0.1.2055, and the host answering each packet with ICMP port "
               "unreachable (it also shows SNMP to 10.1.0.1 and syslog from it, which are fine). The other two "
               "devices send to 9995. sudo python3 lab.py fix has the customer point the export at 9995. In the "
               "field there are two right fixes: the customer changes the export, or the agent listens on their port "
               "too. Kentik SE team: confirm where the agent's flow port is set."},
    {"id": "questions", "track": "explore", "engine": 0, "label": "Explore", "title": "Common questions", "art": "questions",
     "time": 25, "level": "Easy", "course": "twelve-questions",
     "line": "Case 1 was one question. Here are the others customers ask, answered from your own data.",
     "goal": "Use Data Explorer on your own data. Name the group by, measure and filter each time.",
     "find": ["Who are the top talkers, and which application moves the most?", "What leaves for the internet?",
              "How much does the branch send to the HQ servers?"],
     "steps": [
         {"cmd": "sudo python3 lab.py start 0", "text": "Put the network back to healthy."},
         "In **Data Explorer**, filter to the site `Lab network`. Who are the top talkers? Which application moves the "
         "most bytes?",
         "Which destination has the most flows but almost no bytes? Why would that be?",
         "Filter to one device, `edge-rtr-01`. What leaves for the internet, and through which interface?",
         "How much traffic does the branch (`10.2.20.0/24`) send to the HQ servers (`10.1.60.0/24`)?",
         "Switch to all three of its devices. Why did the total for HQ users roughly double?",
     ],
     "look": "A different table for each question, built by changing only the dimensions, the metric and the filters.",
     "stuck": "Start every question from the same query, filtered to the site Lab network, and change one thing "
              "at a time.",
     "key": "Group by, measure, filter. Every question is three moves.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "Top internet destination by bytes: software updates (13.64.0.221) or the shop (203.0.113.10). Top "
               "internal server: app-01 (10.1.60.25). DNS (UDP 53 to 198.51.100.53) has the most flows and the fewest "
               "bytes. edge-rtr-01 and core-sw-01 send the most flow. The HQ total doubles across all devices because "
               "each conversation is seen by two of them. Run it as a race in pairs."},

    # Brian, Dec 14, 2026: right after the duplication lesson. Three devices on one path, each exporting the same
    # conversations (klab/dup.py); counted at the internet links with the rules from the enrichment break.
    {"id": "dup", "track": "explore", "engine": 14, "label": "Lab 14", "art": "duplication",
     "time": 15, "level": "Easy", "course": "duplication", "portal_only": True,
     "line": "The ISPs bill for one number. Kentik shows about three times it.",
     "goal": "Find out why the totals differ, and count the office's internet traffic once.",
     "find": ["How many devices report the same traffic?", "Where does the traffic come in from the internet?",
              "What does each ISP carry?"],
     "steps": [
         "In **Data Explorer**, filter to the site `Duplication`, take off every dimension, and look at the last hour "
         "in bits per second. Note the total.",
         "Group by **Device Name**. How many devices report this traffic, and how do their totals compare?",
         "Group by **Source Provider** instead. Which rows are the ISPs, and what do they add up to?",
         "Filter on **Source Network Boundary** equals **External**. Does it match the ISPs' bills? If it's empty, "
         "give the rule from the enrichment break more time.",
     ],
     "look": "Three devices with nearly the same total, and ISP-A and ISP-B adding up to about 400 Mbps: what the "
             "ISPs bill.",
     "stuck": "No ISPs under Source Provider? Check your rules in **Interface Classification** caught the internet "
              "links. Stay on the one site.",
     "key": "Kentik keeps every copy. To measure, count at the door the traffic came in by.",
     "needs": ["agent", "devices", "interface-rules"], "adds": [],
     "answer": "Every conversation crosses dup-core-01 (Eth1/1 to Eth1/49), dup-fw-01 (Gi0/0 to Gi0/1) and "
               "dup-edge-01 (Gi0/0/2 to an ISP link), and each exports it. Grouped by device, the three are nearly "
               "equal; the site total is about three times what the ISPs carry. Source Provider: ISP-A (203.0.113.x: "
               "video calls and web) about 300 Mbps, ISP-B (198.51.100.x: the CRM, file sync and DNS) about 100 "
               "Mbps; the rows with no provider are the inside copies and the uploads. Source Network Boundary "
               "External gives the same once the classification reaches new flow (up to three hours). Filtering "
               "to dup-edge-01 alone also works: one point of view. Uploads count once with Destination Provider "
               "or Destination Network Boundary External. Kentik SE team: confirm the dimension names Source "
               "Provider and Source Network Boundary as Data Explorer shows them."},

    # ---------------------------------------------------------------- cases
    # Brian, Dec 11, 2026: his grid lab from presentation-hub, after the lesson on what vendors put in flow records
    # (vendor-fields). One Palo Alto firewall, onboarded by lab.py up as one, and solved with Firewall Event.
    {"id": "grid", "track": "explore", "engine": 13, "label": "Grid lab", "art": "grid",
     "time": 20, "level": "Medium", "course": "vendor-fields",
     "line": "The Sydney grid member keeps dropping off the grid. The office says the network is fine.",
     "goal": "Find where the grid's traffic stops, and use what only a firewall's record carries to say why.",
     "find": ["Where does the Sydney member's traffic stop?", "What does the firewall say it did with it?",
              "Why are Sydney's office users fine, and what should change?"],
     # All in the portal, like cases 1 and 2: the trouble comes back by itself at :25 and :55.
     "portal_only": True,
     "steps": [
         "In your portal's **Devices**, find `dc-fw-01` in the site `Grid offline`. What type of device is it?",
         "In **Data Explorer**, filter to the Sydney grid member, `10.70.1.10`, and the Grid Master, `10.20.1.5`, "
         "and look at the last hour. When does it go quiet, and on which ports does it try?",
         "Add the dimensions only a Palo Alto record carries: **Firewall Event** and **Application ID**. Group by "
         "them with **Destination Port** and **Input Interface**.",
         "Now do the same for the Sydney office's users, `10.70.20.0/24`. What is different?",
         "Write two sentences for the network team: what happens, and what should change.",
     ],
     "look": "The member's tries on UDP 1194 and 2114, what the firewall did with each, and which interface they came "
             "in on, at the same minutes the office's traffic moves to that interface and keeps working.",
     "stuck": "No firewall dimensions? The device must be a Palo Alto Networks Firewall in Kentik. Not there at all? "
              "Run `sudo python3 lab.py up` again: it adds what's missing.",
     "key": "Some vendors put more than addresses and ports in a flow record. Kentik reads it, so the firewall says "
            "why.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "Every half hour (:25 and :55) Sydney moves to the new SD-WAN circuit: dc-fw-01 sees it on ethernet1/4 "
               "(zone apac-sdwan) instead of ethernet1/3 (apac-wan). For a minute nothing comes from Sydney and the "
               "tunnel is deleted (Firewall Event 2). Then the office's users come back on ethernet1/4 and are fine, "
               "but every try from the grid member 10.70.1.10 to the Grid Master 10.20.1.5 on UDP 1194 (the VPN "
               "tunnel, every 10 s) and 2114 (key exchange, every 30 s) is denied (Firewall Event 3, App-ID "
               "not-applicable, output interface 0). The office rule has the new zone; the grid rule only has "
               "apac-wan. Fix: add apac-sdwan to the grid rule. After ten minutes Sydney goes back to MPLS: a key "
               "exchange, a new tunnel (created) and a burst of catch-up replication. London (10.80.1.10, "
               "ethernet1/2) never drops. Kentik SE team: confirm the dimension names Firewall Event and "
               "Application ID in a student portal, and that a device of type Palo Alto Networks Firewall fills them."},
    {"id": "case-1", "track": "cases", "engine": 6, "label": "Case 1", "art": "crawling",
     "time": 20, "level": "Medium", "course": "case-crawling",
     "line": "Phones are ringing at one office. The ISP says it isn't them.",
     "goal": "Find what the traffic is, who is behind it, and what you'd tell the service desk.",
     "find": ["What is filling the internet link?", "Is it one person or everyone?",
              "What should change, and how will you know it worked?"],
     # Brian, Dec 11, 2026: all in the portal, no commands; the trouble comes back by itself every half hour.
     "portal_only": True,
     "steps": [
         "In **Data Explorer**, filter to the site `Slow internet` and look at the last hour. When does the total jump?",
         "Use some dimension filters to see if you can figure out where all the traffic is coming from.",
         "What are some automatically enriched dimensions that can help us in identifying this traffic?",
     ],
     "look": "One outside source taking most of the link, to many inside addresses at the same moment, every half "
             "hour, and a name for who it is.",
     "stuck": "Stay on the one site and compare a quiet ten minutes with a busy one. Look at where the bytes come "
              "from, not where they go.",
     "key": "Kentik's own enrichment turns an address into a name: who owns it, and what it is.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "Software updates from 13.64.0.221 (Microsoft), pulled by nearly every user of the office "
               "(10.11.20.0/24) at once, filling its 100 Mbps internet link on slow-edge-01 for ten minutes at :00 and "
               ":30. Group by Source IP, then add Source ASN, Source Public Cloud Provider and Source Public Cloud "
               "Service: the built-in enrichment names Microsoft without any setup. Spread or cache the updates."},
    # Brian, Dec 11, 2026: case 2 is his blast radius lab (klab/blast.py), all in the portal like case 1.
    {"id": "case-2", "track": "cases", "engine": 7, "label": "Case 2", "art": "dns-alert",
     "time": 25, "level": "Medium", "course": "case-dns", "portal_only": True,
     "line": "One laptop, one lookup, one alert. That's all security has.",
     "goal": "Work out the blast radius: what the laptop did before the block, and what it reached after.",
     "find": ["What did the laptop do before the block?", "Which servers did it reach?",
              "Did anything leave, and where to?", "Who else is doing the same?"],
     "steps": [
         "In **Data Explorer**, filter to the site `DNS alert` and to source address `10.42.7.23`, and look at the "
         "last hour. When does its traffic change?",
         "Look at the ten minutes before that change. Which outside address does it talk to, and how often? Does "
         "Kentik's threat intelligence know it?",
         "Now the ten minutes after. Group by destination address and port: which servers does it reach, and how "
         "much comes back?",
         "Did anything leave? Add the destination's public cloud dimensions. Where did it go, and how much?",
         "Put the laptop's address as the destination instead: which office hosts answered it? Then filter on the "
         "outside address from step 2: who else talks to it?",
     ],
     "look": "A timeline for one laptop: what it did before the block, every server and host it reached after it, "
             "what left and where to, and anyone else now doing the same.",
     "stuck": "Compare the ten minutes before the change with the ten after. Then flip the filter: the laptop as the "
              "destination shows who answered it.",
     "key": "The alert is one moment. Flow shows the blast radius: before, after, and who else.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "The block happens at :10 and :40. Before it (ten minutes): 10.42.7.23 calls 143.255.14.147 on TCP 443 "
               "once a minute, by address, so DNS never saw it, and sweeps dc01 (10.22.1.10) with LDAP about once a "
               "second. After it: it retries the blocked name twice a second; scans every address in the HR and eng "
               "VLANs on TCP 445, one a second, and only 10.42.9.12 and 10.42.12.30 answer; reads about 100 MB a "
               "minute from fs01 (10.22.1.20); sends about 90 MB a minute to 52.217.94.208, which Kentik names AWS "
               "S3; tries payments-db (10.32.8.40) on 1433 every 15 s with no reply; and 10.42.9.12 starts calling "
               "143.255.14.147 too. Ten minutes later both laptops go quiet (quarantined). Kentik SE team: confirm "
               "the threat intelligence and public cloud dimension names, and what they show for 143.255.14.147 "
               "and 52.217.94.208."},
    {"id": "case-3", "track": "cases", "engine": 8, "label": "Case 3", "art": "attack",
     "time": 15, "level": "Medium", "course": "case-attack",
     "line": "The link is full, the web server stops answering, and none of it looks like customers.",
     "goal": "Describe the attack in one sentence: what, from where, at what.",
     "find": ["What is arriving, and from how many sources?", "What marks it out from normal traffic?",
              "What alert would have told you in the first minute?"],
     "steps": [
         {"cmd": "sudo python3 lab.py start 8", "text": "Open the case. Its trouble starts again now: give it five minutes."},
         "In **Data Explorer**, filter to the site `Website down` and look at traffic arriving from the internet. "
         "What is the top destination?",
         "Filter to that destination. Group by protocol and by source port. What stands out?",
         "Count the source addresses. Ten? Hundreds?",
         "Write the one sentence a provider or a mitigation tool would need.",
     ],
     "look": "One inside address receiving one kind of packet from many outside addresses.",
     "stuck": "Compare with a quiet ten minutes on the same site. What is there now that wasn't there then?",
     "key": "An attack looks like nothing else: many sources, one target, one kind of packet.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "A UDP flood from source port 53 (a DNS reflection pattern) from hundreds of outside addresses to web-01 "
               "(10.13.60.10), arriving through web-edge-01, ten minutes in every thirty. Then build the alert that "
               "catches it."},
    # Brian, Dec 11, 2026: AI Advisor moves to day 1, right before the wrap. Run the day's labs back as prompts, and
    # check each answer against what the room found by hand in Data Explorer. Two tiles, so each fits on one screen.
    {"id": "ai", "track": "explore", "engine": None, "label": "AI Advisor", "title": "Run it back with AI Advisor",
     "art": "ai", "time": 20, "level": "Easy", "course": "ai-lab", "portal_only": True,
     "line": "You answered these by hand today. Ask AI Advisor the same questions, and check its work.",
     "goal": "Ask AI Advisor the questions you answered in Data Explorer, and compare its answers and queries with "
             "yours.",
     "find": ["Does its answer match yours?", "Which queries did it run? The same ones you built?",
              "What did it miss, or get wrong?"],
     "steps": [
         {"portal": True, "cmd": "Which of my sites and devices sent flow in the last hour, and which site sent the "
          "most traffic?", "text": "**First look.** Open **AI Advisor** and ask this."},
         {"portal": True, "cmd": "On the site Lab network, who were the top talkers in the last hour, and which "
          "application moved the most bytes?", "text": "**Common questions.**"},
         {"portal": True, "cmd": "Users at the site Slow internet say the internet crawls every half hour. What fills "
          "its internet link, who is behind it, and who owns the source?", "text": "**Case 1.**"},
         "For each answer, open a step's details. Is it the same group by, measure and filter you used? What did it "
         "miss?",
     ],
     "look": "Answers that match what you found by hand, with the queries behind them, and one thing you'd tell it "
             "to do differently.",
     "stuck": "A vague answer? Add the site, a device or an address, and a time range, to the question.",
     "key": "AI Advisor runs the same queries you learned today. Check its work.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "First look: eleven devices in seven sites; Website down usually sends the most (its attack), then the "
               "Lab network. Common questions: app-01 (10.1.60.25), software updates (13.64.0.221) and the shop "
               "(203.0.113.10) on top; https moves the most bytes; DNS has the most flows and the fewest bytes. "
               "Case 1: software updates from 13.64.0.221, Microsoft by Source ASN and Source Public Cloud Provider, "
               "pulled by nearly every user in 10.11.20.0/24 at :00 and :30, filling slow-edge-01's 100 Mbps link. "
               "Let the room find the gaps: AI Advisor may not know the link's size or what 10.11.20.0/24 is "
               "without network context. Kentik SE team: confirm AI Advisor is on in the students' portals and "
               "the labels (AI Advisor, the step details)."},
    {"id": "ai-cases", "track": "explore", "engine": None, "label": "AI Advisor", "title": "Run the cases back",
     "art": "ai", "time": 25, "level": "Medium", "course": "ai-lab", "portal_only": True,
     "line": "The harder cases, as prompts. Then keep the best one as a runbook.",
     "goal": "Ask AI Advisor about the DNS alert, the attack and the grid member, compare its answers with yours, "
             "and save one session as a runbook.",
     "find": ["Does it find the blast radius you found?", "Does it read the firewall's own fields?",
              "Which answer would you hand to a colleague as a runbook?"],
     "steps": [
         {"portal": True, "cmd": "Our DNS security blocked 10.42.7.23 for looking up a known-bad domain. What did it "
          "do in the ten minutes before and after the block, did anything leave the network, and is anyone else "
          "doing the same?", "text": "**Case 2.**"},
         {"portal": True, "cmd": "The web server at the site Website down stops answering every half hour. What is "
          "arriving, from how many sources, and what marks it out from normal traffic?", "text": "**Case 3.**"},
         {"portal": True, "cmd": "Our Infoblox grid member 10.70.1.10 keeps dropping off the grid for ten minutes at "
          "a time. Where does its traffic to the Grid Master 10.20.1.5 stop, and what does dc-fw-01 say it did "
          "with it?", "text": "**The grid lab.**"},
         "Turn the session you liked best into a runbook. Read the steps it wrote: would a colleague get the same "
         "answer?",
     ],
     "look": "Three answers checked against yours, and a saved runbook you could hand to a colleague.",
     "stuck": "If it stops short, ask the next question yourself: \"Group that by destination port\", or \"Add Firewall "
              "Event\".",
     "key": "Check the evidence, then keep the good ones as runbooks.",
     "needs": ["agent", "devices"], "adds": ["runbook"],
     "answer": "Case 2: a beacon to 143.255.14.147 on TCP 443 once a minute before the block (threat intelligence "
               "should know it), then an SMB scan of the HR and eng VLANs (10.42.9.12 and 10.42.12.30 answer), "
               "about 100 MB a minute from fs01 (10.22.1.20), about 90 MB a minute to 52.217.94.208 (AWS S3), "
               "unanswered tries at payments-db (10.32.8.40) on 1433, and 10.42.9.12 calling the C2 too. Case 3: a "
               "UDP flood from source port 53, hundreds of outside sources, to web-01 (10.13.60.10). Grid: every "
               "try from 10.70.1.10 on UDP 1194 and 2114 is denied (Firewall Event 3) on ethernet1/4, the SD-WAN "
               "interface, while the office's traffic there is allowed; London is fine. Watch whether it uses "
               "Firewall Event without being told. Kentik SE team: confirm AI Advisor reads device-specific "
               "dimensions (Firewall Event) and threat intelligence, and the label for saving a session as a "
               "runbook."},
    # Brian, Dec 14, 2026: after "Run it back", teach AI Advisor your network. Custom network context is what's
    # always true about the network, read in every conversation (for Claude users, like a CLAUDE.md); a runbook is
    # how to do one job (like a skill). What students paste is in kentik-ai/. The lesson before it is ai-teach.
    {"id": "ai-context", "track": "explore", "engine": None, "label": "AI Advisor", "title": "Give AI Advisor your network",
     "art": "ai", "time": 15, "level": "Easy", "course": "ai-teach", "portal_only": True,
     "line": "Ask two questions, give AI Advisor notes about your network, then ask again.",
     "goal": "Add custom network context to your portal, and see what it changes in AI Advisor's answers.",
     "find": ["What did it not know before the notes?", "Which lines of the notes did it use after?",
              "What would you write down for your own customer?"],
     "steps": [
         {"portal": True, "cmd": "How much traffic does the site Duplication really take in from the internet? Use "
          "the last hour.", "text": "**Before.** In **AI Advisor**, start a **+ New** conversation and ask this. "
          "Keep the answer."},
         {"portal": True, "cmd": "Which of our most important applications are busiest right now, and does anything "
          "look unusual?", "text": "Ask this too."},
         {"portal": True, "doc": "network-context.md", "cmd": _doc("network-context.md"),
          "text": "Open **Organization Settings**, then **Kentik AI**, and find the custom network context. Paste all "
          "of this, and save."},
         "**After.** Start a **+ New** conversation and ask both questions again.",
         {"portal": True, "cmd": "Who should I call about the internet link at the site Website down?",
          "text": "Ask something only the notes know."},
         "Put the answers side by side. What changed? Which lines of the notes did it use?",
     ],
     "look": "Answers in your words: the Duplication site counted once, at its internet links, the applications "
             "named in order, and the right number to call.",
     "stuck": "No network context in **Kentik AI**? It needs a Super Administrator: tell the instructor. Answers "
              "didn't change? Start a **+ New** conversation after you save.",
     "key": "Write down what's true about your network once. Every answer after that uses it.",
     "needs": ["agent", "devices"], "adds": ["network-context"],
     "answer": "Before: AI Advisor most likely adds up all three Duplication devices (well over a gigabit) and can't "
               "say which applications matter to this customer. After: about 400 Mbps, counted at dup-edge-01's two "
               "internet links; Orders App, the website, CRM, ERP and the Grid by name, in that order; Mbps, UTC and "
               "the verdict first. The contact: ISP-B's NOC, +1 555-0111 (web-edge-01's link is ISP-B), or the "
               "network team. Answers vary from run to run; what matters is that the room sees the notes used. "
               "kb.kentik.com's AI Advisor page (updated Nov 10, 2026): custom network context is Markdown, up to "
               "100K characters, used in all conversations in the organization, set by a Super Administrator in "
               "Organization Settings, Kentik AI. Kentik SE team: confirm the label in the students' portals, that "
               "a trial portal's owner is a Super Administrator, and that a new conversation reads a change at once."},
    {"id": "ai-runbook", "track": "explore", "engine": 8, "replay": True, "label": "AI Advisor",
     "title": "Teach AI Advisor a job", "art": "ai", "time": 25, "level": "Medium", "course": "ai-teach",
     "line": "Write down how you check a full link and a traffic surge, then run them by name and from an alert.",
     "goal": "Add two runbooks, run one by name, and let an alert start the other.",
     "find": ["Did it follow your steps, in order?", "Did it pick the runbook when you didn't name it?",
              "What would you change in the runbook after seeing it run?"],
     "steps": [
         {"portal": True, "doc": "runbook-full-internet-link.md", "cmd": _doc("runbook-full-internet-link.md"),
          "text": "In **Organization Settings**, **Kentik AI**, open **Runbooks** and choose **+ Add Runbook**. Name "
          "it `Full internet link`, describe it as `Is a site's internet link full, and with what?`, and paste this "
          "as its instructions."},
         {"portal": True, "cmd": "Run the Full internet link runbook for the site Slow internet, over the last hour.",
          "text": "In **AI Advisor**, start a **+ New** conversation and ask for it by name."},
         {"portal": True, "cmd": "Users at the site Slow internet say the internet is slow. Why?",
          "text": "Start another and don't name it. Does it pick the runbook by itself?"},
         {"portal": True, "doc": "runbook-traffic-surge.md", "cmd": _doc("runbook-traffic-surge.md"),
          "text": "Add a second runbook, `Traffic surge on a server`, with this. Under **Alert Policy Assignments**, "
          "pick the alert policy you built for web-01."},
         {"cmd": "sudo python3 lab.py start 8", "text": "On your lab host, start Case 3's traffic again. It runs for "
          "ten minutes."},
         "When the alert fires, open it and choose **Investigate with AI Advisor**. Does it follow your runbook? "
         "Which steps did it skip?",
         {"portal": True, "doc": "runbook-blocked-host.md", "cmd": _doc("runbook-blocked-host.md"),
          "text": "Done early? Add `Blocked host` with this, then ask it about `10.42.7.23`."},
     ],
     "look": "Two runbooks saved, an answer that follows the first one's steps and ends with its output, and an "
             "alert investigation that starts from the second.",
     "stuck": "No alert yet? Give it five minutes after the start command, and check your policy is on. Can't assign "
              "it? Ask by name instead: \"Run the Traffic surge on a server runbook for 10.13.60.10, over the last "
              "15 minutes.\"",
     "key": "A runbook turns your best investigation into one anyone can run, from a question or an alert.",
     "needs": ["agent", "devices", "alert-policy", "network-context"], "adds": ["runbooks"],
     "answer": "By name: AI Advisor should find slow-edge-01's Gi0/0/0 (100 Mbps, from the network context), the "
               "peaks at :00 and :30 near 100%, software updates from 13.64.0.221 (Microsoft) pulled by most of "
               "10.11.20.0/24, verdict Full, with the runbook's output layout. Without the name it may or may not "
               "pick the runbook: Kentik's product update \"AI Advisor Can Now Create Runbooks\" says it selects a "
               "relevant one automatically. From the alert: the UDP flood from source port 53 to web-01, hundreds of "
               "sources, an attack with High confidence; the link (ISP-B, 1 Gbps) and the call to ISP-B's NOC if it "
               "fills. Blocked host: 10.42.7.23's beacon to 143.255.14.147, the SMB scan, fs01's data and the S3 "
               "upload, 10.42.9.12 doing the same: Leaking. kb.kentik.com's AI Advisor page (updated Nov 10, 2026): "
               "runbooks are Markdown recipes, can be assigned to alert policies, and Investigate with AI Advisor "
               "on an alert starts with the assigned one. Kentik SE team: confirm the Runbooks labels (+ Add "
               "Runbook, Alert Policy Assignments) in the students' portals, that a trial portal's owner can add "
               "them, and automatic selection."},
    {"id": "case-4", "track": "cases", "engine": 12, "label": "Case 4", "art": "outage",
     "time": 20, "level": "Medium", "course": "case-outage",
     "line": "The branch drops for a minute, then crawls, then it's fine. Again and again.",
     "goal": "Explain what happens at the branch each time, with evidence from flow, NMS, syslog and traps.",
     "find": ["When does it start, and how long does it last?", "Where does the branch's traffic go while it crawls?",
              "What does the router itself say at those moments?"],
     "steps": [
         {"cmd": "sudo python3 lab.py start 12", "text": "Open the case. Its trouble starts again now: give it five minutes."},
         "In **Data Explorer**, filter to the site `Branch outage` and look at the last hour. When does the traffic "
         "change?",
         "Group by interface. What happens on each one at those moments?",
         "Open the router in NMS: how is each interface doing, and how full does each one run?",
         "Look at the router's syslog and traps around the same minutes. What do they say?",
         "Write two sentences for the branch manager: what happens, and what should change.",
     ],
     "look": "A minute where the branch's traffic stops, a stretch where it crawls, and the router's own messages at "
             "exactly those minutes.",
     "stuck": "Line up the clocks: the flow chart, the NMS graphs and the messages all show the same minutes.",
     "key": "Flow shows where the traffic went. SNMP, syslog and traps say why. Together they tell the whole story.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "The main WAN link (Gi0/0/0, MPLS, 100 Mbps) goes down for ten minutes every half hour: one minute "
               "with no traffic, then everything moves to the 20 Mbps LTE backup (Gi0/0/1), which runs full. Syslog "
               "(%LINK-3-UPDOWN, %LINEPROTO-5-UPDOWN) and traps (linkDown, linkUp) mark both changes; NMS shows the "
               "link down and the backup near 97%. Fix: ask the provider about the main link, and a bigger backup or "
               "QoS so the important apps fit. NMS needs the agent ID and SNMP credential at setup. Kentik SE team: "
               "confirm syslog and traps show for these devices in a student portal."},
    {"id": "cold-case", "track": "cases", "engine": 10, "label": "Cold case", "title": "The cold case", "art": "cold-case",
     "time": 30, "level": "Hard", "course": "cold-case",
     "line": "Two days of your own data. Show the CIO something they didn't know.",
     "goal": "Find what is leaving the network that shouldn't be, and say it in two sentences.",
     "find": ["What is leaving the network that doesn't belong?", "Which system is behind it, and since when?",
              "How would you explain it to the CIO in two sentences?"],
     "steps": [
         {"cmd": "sudo python3 lab.py start 10", "text": "Start the case. Give it ten minutes while you plan."},
         "Decide your three moves before you click: what to group by, what to measure, what to filter.",
         "Find it in your own portal, on the site `Lab network`. Use anything from the last two days, including AI "
         "Advisor.",
         "Work out which system it is, where the traffic goes, and when it started.",
         "Write your two sentences for the CIO.",
     ],
     "look": "One system that has no business talking to the internet, sending a steady stream to one outside address.",
     "stuck": "Start from traffic leaving through edge-rtr-01 to the internet and group by source address. Who is on "
              "that list that wasn't yesterday?",
     "key": "The best demo is the customer's own surprise.",
     "needs": ["agent", "devices"], "adds": [],
     "answer": "db-01 (10.1.60.40), a database server, is sending a large steady stream to 198.51.100.200 on port 22, "
               "starting when the case began. Servers that only ever answered inside the network don't open "
               "connections to the internet. About 50 minutes: 30 to investigate, 10 for two presentations, 10 to "
               "debrief."},

    # ---------------------------------------------------------------- beyond flow
    {"id": "alerting", "track": "platform", "engine": 8, "replay": True, "label": "Alerting",
     "title": "Build your first alert", "art": "alerting",
     "time": 15, "level": "Medium", "course": "alerting-basics",
     "line": "Turn the query that found Case 3 into an alert that would have caught it.",
     "goal": "Turn the query that found the attack into an alert policy.",
     "find": ["What is normal for this server?", "Where should the line go?", "Does the alert clear when the attack stops?"],
     "steps": [
         {"cmd": "sudo python3 lab.py start 8", "text": "Start Case 3's traffic again now. It runs for ten minutes."},
         "In your portal, open the alerting section and start a new alert policy for traffic.",
         "Give it the query from Case 3: traffic to destination `10.13.60.10`, measured in bits per second.",
         "Set a threshold well above the server's normal traffic and well below the attack.",
         "Make it fire after a few minutes above the line, save it, and watch for the alert.",
         "When the attack stops, ten minutes after it started, does the alert clear?",
     ],
     "look": "An active alert naming web-01, which clears a few minutes after the attack stops.",
     "stuck": "Check the server's normal and attack traffic in **Data Explorer** first, and put your line between them.",
     "key": "You found it by looking. An alert finds it for you, in the first minute.",
     "needs": ["agent", "devices"], "adds": ["alert-policy"],
     "answer": "The attack runs ten minutes from the start command (and every half hour on the clock), so a "
               "well-built policy fires while they watch, then clears. Kentik SE team: confirm students' portals "
               "include alerting."},
    {"id": "nms", "track": "platform", "engine": 11, "label": "NMS", "art": "nms",
     "time": 30, "level": "Medium", "course": "lab-nms",
     "line": "The customer turned SNMP on and added the host. No metrics appear.",
     "goal": "Prove SNMP works from the agent's host, then see the host's health in your portal.",
     "find": ["Does the host answer SNMP at all?", "Does it answer with the details the customer gave you?",
              "What does Kentik show once it works?"],
     "steps": [
         {"cmd": "sudo python3 lab.py start 11", "text": "Open the ticket. The lab turns on SNMP on this host."},
         "Ask the customer for the SNMP details.",
         {"cmd": "python3 lab.py snmp test <community>", "text": "Test what they gave you, from the agent's host. No "
          "answer? Ask what changed."},
         "In your portal, add this host to NMS: address `127.0.0.1`, SNMP version 2c, the community string that "
         "worked, polled by your Universal Agent.",
         "Wait for the first poll, then open the device in NMS. Find its CPU, memory and interfaces.",
     ],
     "look": "The host as a device in NMS with real CPU, memory and interface graphs.",
     "stuck": "No answer to the test at all? Launch the lab again and read what it says about snmpd.",
     "key": "Test the credentials yourself from the agent's host before you blame Kentik.",
     "needs": ["agent"], "adds": ["nms-device"],
     "answer": "The customer first gives an out-of-date community string (netops-ro); the right one (kentik-ro) comes "
               "out when asked what changed. Needs the snmpd package on the host."},
    {"id": "synthetics", "track": "platform", "engine": None, "label": "Synthetics",
     "title": "Test a courier's website", "art": "synthetics",
     "time": 30, "level": "Easy", "course": "synth-lab",
     "line": "Two tests of one courier, from your agent and Kentik's: how does it feel?",
     "goal": "Test a real website and its DNS from inside and outside, and read what each test measures.",
     "find": ["What do latency, loss and jitter look like on a healthy path?",
              "How long do the page and the DNS answer take, and what do they return?",
              "Does anything change while you watch? When, and which results show it?"],
     "steps": [
         "In your portal, open your Universal Agent and turn on its capability for running synthetic tests.",
         {"cmd": "sudo python3 fix-synthetics.py", "text": "On an Ubuntu 14.04 host, wait a minute, then run this "
          "from the labs folder: the agent's tests need newer libraries than 14.04 has. Then authorize your host as a "
          "private agent for tests in your portal if it asks."},
         {"portal": True, "cmd": SYNTH_URL, "text": "Create an HTTP test of the course's test site, from your private "
          "agent and one of Kentik's global agents. Leave **Enable Ping and Traceroute Testing** on."},
         {"portal": True, "cmd": SYNTH_DNS, "text": "Create a DNS test from the same two agents: this address in **DNS "
          "Server IP(s) to Query**, `" + SYNTH_NAME + "` in **Hostname to Look Up**, and the same address in "
          "**Allowed DNS Results** on the **Health** tab."},
         "On the HTTP test, read the status code, response time, latency, loss, jitter and the path. On the DNS test, "
         "read the answer and how long it took.",
         "Leave both running and look again before the debrief. Did anything change, and when? Which health setting "
         "would have told you?",
     ],
     "look": "Two tests with results from two agents: the page's status, time and path, and the DNS answer and its time.",
     "stuck": "No results yet? Check the agent shows the test capability as running, and give each test two full "
              "intervals. Agent degraded on an Ubuntu 14.04 host? Run sudo python3 fix-synthetics.py. If the page "
              "won't load in a browser, tell the instructor.",
     "key": "Flow says what happened. A test says what it felt like, from where your users are.",
     "needs": ["agent"], "adds": ["tests"],
     "answer": "The test site (Brian's VM, site_for_synth) is slow for ten minutes from :05 and :35 past every hour "
               "(UTC): ping replies get about 250 ms more delay with 5% loss, and the page answers about 1.5 s later; "
               "the HTTP test's response time and its ping results both show it. The same VM answers DNS for "
               + SYNTH_NAME + ": for the first five minutes of a spell 1.2 s late, for the last five at once but with "
               "203.0.113.66, which Allowed DNS Results marks unhealthy, the way a hijacked or mistyped record looks. "
               "Start the lab at about :55 or :25 so a slow spell lands while it runs, or run `sudo synthctl slow on` "
               "on the VM (`synthctl status` shows the clock; `sudo synthctl slow auto` goes back). If the VM's "
               "address changes, change SYNTH_URL and SYNTH_DNS in catalog.py. Labels from kb.kentik.com's Test "
               "Settings Reference (updated Jul 2, 2026, as Brian pasted it on Dec 14, 2026). Kentik SE team: confirm "
               "the portal steps and the DNS test type's name in the students' portals."},
]

# What each kind of thing a lab adds is called on the site, and whether a reset can take it out.
ADDS = {
    "agent": "your Universal Agent",
    "manual": "edge-rtr-01, core-sw-01 and branch-rtr-01, the three devices you added by hand",
    "devices": "the labs' other eight devices and their seven sites",
    "alert-policy": "the alert policy you built",
    "nms-device": "this host as a device in NMS",
    "tests": "the HTTP and DNS tests of the course's test site",
    "network-context": "the custom network context you added",
    "runbook": "the runbook you saved from AI Advisor",
    "runbooks": "the runbooks Full internet link, Traffic surge on a server and Blocked host",
    "custom-dimension": "the custom dimension Network Assets",
    "custom-apps": "the custom applications CRM, Orders App and Infoblox Grid",
    "interface-rules": "the two interface classification rules",
}


def by_id(lab_id: str) -> Optional[Dict]:
    return next((lab for lab in LABS if lab["id"] == lab_id), None)


def for_engine(n: int) -> Optional[Dict]:
    """The lab whose own page belongs to engine lab n (not a replay)."""
    return next((lab for lab in LABS if lab["engine"] == n and not lab.get("replay")), None)


def public(lab: Dict) -> Dict:
    """What the site may show anyone: the lab without its answer, plus the ticket and hint count from labs.py."""
    out = {k: v for k, v in lab.items() if k != "answer"}
    n = lab["engine"]
    if n and not lab.get("replay"):                  # a replay reuses a case's traffic, not its ticket
        eng = labs.LABS[n]
        out.setdefault("title", eng["title"])
        out["ticket"] = {"from": labs.CUSTOMER, "lines": eng["ticket"]}
        solo = lab.get("tour") or lab.get("portal_only")     # no side column
        out["hints"] = 0 if solo else len(eng["hints"])
        if not (solo or lab.get("guided")):     # a guided lab's steps say what to do
            out["asks"] = sorted(set(labs.QUESTIONS))
    else:
        out["hints"] = 0
    out["adds_text"] = [ADDS[a] for a in lab["adds"]]
    return out


def catalog() -> Dict:
    return {"tracks": TRACKS, "labs": [public(lab) for lab in LABS], "questions": labs.QUESTIONS,
            "customer": labs.CUSTOMER, "adds": ADDS}
