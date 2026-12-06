# Week 7 – Pen-Testing Reconnaissance and Scanning

## 1. Aim
The lab covers the first two phases of a penetration test: reconnaissance (finding out about a target) and scanning (finding which services it exposes). I gathered public information about a real domain, read a web server's headers from the outside, wrote a TCP port scanner, and compared it with nmap's service detection. Then I mapped each activity to the lecture's six-phase methodology. Beyond the sheet:
- made the scanner concurrent and timed it
- added banner grabbing
- checked the scanner's accuracy against what the operating system says is listening
- audited security headers on my own local services

Targets, and why I was allowed to use them:
- python.org: passive lookups only, through public registries and third-party services (DNS, certificate transparency logs, an IP lookup service), plus one normal web request for its headers, the same as visiting the site.
- 127.0.0.1: my own Mac, including a small test web server the notebook starts on port 8080.
- scanme.nmap.org: the Nmap project's test server, which anyone may scan as long as they don't hammer it. I scanned ports 1–100 twice, once sequentially and once concurrently, to time them.

No other third-party systems were scanned. Scanning without permission is an offence under the Computer Misuse Act 1990.

The evidence for every task is the saved output in week7exercises.ipynb, run on 4 December 2026, which shows each target and result next to the code that produced it. The tables in this README are copied from those outputs. I haven't used screenshots.

## 2. Key concepts
- The pen-testing methodology (lecture): six phases, each feeding the next.
  1. Reconnaissance: gather information.
  2. Scanning and enumeration: find live hosts, open ports and services.
  3. Vulnerability assessment: match what was found against known weaknesses.
  4. Exploitation: prove a weakness can be used.
  5. Post-exploitation: see how far access goes.
  6. Reporting.

  This lab stops at the start of phase 3, because exploitation needs explicit permission and a defined scope.
- Black, white and grey box testing (lab sheet): a black box tester starts with no inside knowledge, like my header check of python.org from the outside. A white box tester has full knowledge, like my accuracy check, where I asked my own operating system what was really listening. Grey box sits in between, for example a tester given a user account but no source code.
- Passive vs active reconnaissance, and why some recon is passive even though it uses the network: passive means I never interact with the target's own systems. My DNS questions went to Google's public resolver, registration data comes from the registries, subdomains came from certificate transparency logs run by third parties, and the IP lookup came from ipapi.co's database. All of this information has already been published, so asking for it leaves nothing in the target's logs. Network traffic doesn't make something active; contact with the target does. The HEAD request to python.org was active, even if low-risk, because it reached their servers and would appear in their logs. Even "passive" DNS has a small catch: if Google's resolver hasn't cached an answer, it asks python.org's nameservers. Those are run by Amazon Route 53, though, and the query looks like any other visitor's.
- Port states: a port is open if a service accepts the connection, and closed if the host replies with a reset because nothing is listening. It's filtered if nothing comes back at all, usually because a firewall dropped the packet, so the scanner can't tell which.
- TCP connect scan vs SYN scan, and why it matters for detection:
  - A connect scan asks the operating system to open a normal connection (connect()), so the full three-way handshake happens: SYN, SYN-ACK, ACK. The connection is handed to the application, which can log it, and then it's closed. It needs no special privileges, which is why my scanner and nmap without sudo both use it.
  - A SYN ("half-open") scan builds raw packets itself. It sends a SYN, and a SYN-ACK back means the port is open. It then sends a reset instead of the final ACK, so the connection never completes and the application never sees it. That's faster and needs root.
  - For detection, a connect scan leaves completed connections in the target's connection tables and logs. A SYN scan avoids application logs but shows up to firewalls and intrusion detection as lots of half-open connections. In my run, the connect scan left nothing in my web server's log, because the server only logs requests and the scanner never sent one. The banner grab and nmap's probes did appear. So what a defender sees depends on where they're looking, not just on the scan type.
- What -sV adds, and how service detection works: a plain port scan only says a port is open, and the name next to it is just the one registered for that port number. -sV connects to each open port and works out what is really running:
  - It first waits to see whether the service introduces itself (a banner).
  - If not, it sends a series of protocol-specific probes from its database (HTTP requests, RTSP, TLS handshakes and others).
  - It matches the replies against patterns to identify the service, product and version.

  My test server's log shows those probes arriving, including GET /, POST /sdk, GET /HNAP1 and GET /nmaplowercheck1796404394.
- Banner grabbing: connecting to a port and reading what the service says, or sending a small request and reading the reply. It's a basic form of what -sV does, and it often gives away product names and versions.
- "Not a magic bullet" (lecture): tools only find what they're built to look for, and a clean scan doesn't mean a system is secure.

## 3. What I did
### Task 1 – Domain and IP lookup (WHOIS-style recon)
- The sheet's getDomainInfo resolves the domain to an IP address and asks ipapi.co who owns it. I added three lookups that don't touch the target: DNS records through Google's DNS-over-HTTPS resolver (with a list of outside services the TXT records point to), subdomains from certificate transparency logs on crt.sh, and a WHOIS lookup. The WHOIS lookup didn't return any registration details in this run (see section 4).
- Code: recon.py (getDomainInfo, dnsRecords, vendorHints, ctSubdomains, whoisLookup); week7exercises.ipynb, section 2
- What the result shows:

| source | what it showed for python.org |
|---|---|
| getDomainInfo (sheet) | 151.101.64.223, owned by Fastly, Inc. (AS54113), "San Francisco, United States" |
| DNS A and AAAA records | four IPv4 addresses (151.101.0.223, .64.223, .128.223, .192.223) and four IPv6 addresses, all Fastly's, so the site sits behind a content delivery network |
| NS records | four Amazon Route 53 nameservers (ns-...awsdns...) |
| MX record | mail.python.org, so mail goes to its own server |
| TXT records | domain verification tokens for Google (four), Microsoft 365, GlobalSign, Twilio, OpenAI, Anthropic, Libera.Chat and a status-page service; the SPF record lets Google Workspace and Mailgun send email as python.org |
| certificate transparency logs | 77 hostnames, including staging and preview sites (blog-stage, donate-preview, ghsponsors-stage) and console, buildbot and analytics |

  The "San Francisco" location is misleading. 151.101.x.x addresses belong to Fastly and are served from data centres all over the world, so the IP lookup describes the CDN, not the Python Software Foundation. Behind the CDN, the real origin servers are hidden.

### Task 2 – Black box header check
- The sheet's black_box_recon sends a HEAD request and reads the Server and Content-Type headers. I made it follow redirects and print every hop, plus the headers that reveal caching infrastructure.
- Code: recon.py (headerRecon); week7exercises.ipynb, section 3
- What the result shows:
  - http://python.org answered 301 with Server: Varnish, sending me to https://www.python.org/. That page answered 200 with Server: nginx and Content-Type: text/html.
  - The Via header shows three Varnish caches. X-Served-By names cache nodes at IAD (Washington Dulles) and LHR (London Heathrow), and X-Cache shows MISS, HIT, HIT.
  - Without any inside knowledge, that tells me the site forces HTTPS, uses www as its main address, runs nginx behind Fastly's Varnish caches, and served me from a London cache.
  - It doesn't give away version numbers, which is good practice. An attacker learns the architecture but not which exact software to look up.

### Task 3 – Port scanner with a known open port
- To make sure there was something to find, the notebook starts Python's built-in web server on 127.0.0.1:8080. I ran the sheet's scanner, unchanged, on the sheet's port list. Then I ran my version, which tells closed (reset received) apart from filtered (no answer), names each port with socket.getservbyport, and grabs a banner from each open port.
- Code: scanner.py (scanPorts, scanSequential, serviceName, grabBanner); week7exercises.ipynb, sections 4–5
- What the result shows:
  - The sheet's scanner reported "Open ports on 127.0.0.1: [8080]", the known open port.
  - Across 17 common ports, 5000, 7000 and 8080 were open and the other 14 were closed. None were filtered, since my own machine answers straight away.
  - The banners:

| port | registered name | banner |
|---|---|---|
| 5000 | commplex-main | HTTP/1.1 403 Forbidden, Server: AirTunes/960.13.25 |
| 7000 | afs3-fileserver | HTTP/1.1 403 Forbidden, Server: AirTunes/960.13.25 |
| 8080 | http-alt | HTTP/1.0 200 OK, Server: SimpleHTTP/0.6 Python/3.9.6 |

  - Ports 5000 and 7000 are macOS's AirPlay Receiver. The registered names are old IANA registrations that have nothing to do with AirPlay, which shows a port number on its own isn't proof of what's running.
  - The test server's log was empty after the connect scan, and showed one line ("HEAD / HTTP/1.0" 200) after the banner grab.

### Task 4 – nmap service detection and the comparison table
- Ran the sheet's nmap_scan with -sV through python-nmap 0.7.1 (nmap reported its version as 7.993). The sheet scans ports 1–10, where nothing listens on my Mac, so I scanned 1–1024 plus the ports I knew were in use. Without sudo nmap can't build raw packets, so it used a TCP connect scan like mine. The command was nmap -oX - -p 1-1024,3000,5000,7000,8000,8080 -sV 127.0.0.1.
- Code: week7exercises.ipynb, section 6 (nmap_scan and the comparison)
- What the result shows:

| port | my scanner | registered name | my banner | nmap state | nmap service | nmap version |
|---|---|---|---|---|---|---|
| 5000 | open | commplex-main | AirTunes/960.13.25 (HTTP 403) | open | rtsp | not reported |
| 7000 | open | afs3-fileserver | AirTunes/960.13.25 (HTTP 403) | open | rtsp | not reported |
| 8080 | open | http-alt | SimpleHTTP/0.6 Python/3.9.6 | open | http | SimpleHTTPServer 0.6 Python 3.9.6 |
| time (1,029 ports) | 0.04 s | | | 18.81 s | | |

  - Both tools found the same three open ports and nothing else.
  - nmap correctly identified RTSP on 5000 and 7000, the protocol AirPlay uses, where the port registry was wrong. My HEAD request got a version string (AirTunes/960.13.25) that nmap didn't report. On 8080 both identified Python's SimpleHTTPServer 0.6 on Python 3.9.6.
  - My scan was about 470 times faster because it only connects. -sV spends its time sending probes and waiting for replies.
  - The cost of that detail is noise. In about 12 seconds the test server logged 8 requests from nmap, plus 4 error lines they caused, including requests for /sdk, /evox/about, /HNAP1 and a /nmaplowercheck path that intrusion detection rules can easily recognise. My banner grab produced one line, and my connect scan none.

### Task 5 – Methodology mapping
- A table in the notebook maps each piece of my code to the lecture's phases, whether it's passive or active, and the matching NIST SP 800-115 phase.
- Code: week7exercises.ipynb, section 7
- What the result shows:

| activity | my code | lecture phase | passive or active | NIST SP 800-115 |
|---|---|---|---|---|
| IP address and hosting network | recon.getDomainInfo | Reconnaissance | passive (resolver, ipapi.co) | Discovery |
| WHOIS registration details | recon.whoisLookup | Reconnaissance | passive (registries) | Discovery |
| DNS records and TXT vendor clues | recon.dnsRecords, vendorHints | Reconnaissance | passive (Google DNS) | Discovery |
| subdomains from certificate logs | recon.ctSubdomains | Reconnaissance | passive (crt.sh) | Discovery |
| server and redirect headers | recon.headerRecon | Reconnaissance | active, one normal request | Discovery |
| open, closed and filtered ports | scanner.scanPorts, scanConcurrent | Scanning and enumeration | active | Discovery |
| service names and banners | scanner.serviceName, grabBanner | Scanning and enumeration | active | Discovery |
| service versions | nmap -sV (python-nmap) | Scanning and enumeration | active | Discovery |
| missing security headers, version leaks | recon.auditHeaders | Vulnerability assessment | active, one request | Discovery (vulnerability analysis) |
| checking the scan against the OS | scanner.listeningPorts | quality check of my own scan | white box, own machine | Discovery |
| exploiting what was found | not done | Exploitation | out of scope | Attack |
| keeping or extending access | not done | Post-exploitation | out of scope | Attack |
| write-up | this README | Reporting | – | Reporting |

## 4. Problems and debugging
- On my first run (not the saved one), the nmap section printed "nmap or python-nmap missing", because neither was installed. python-nmap is only a wrapper that runs the nmap program and reads its XML output, so both are needed. I installed nmap with Homebrew and python-nmap into the project's virtual environment, added python-nmap to requirements.txt, and ran the notebook again.
- The WHOIS lookup returned no registration details, and the cause turned out to be three separate problems:
  - My first version asked IANA about the top-level domain ("org"). IANA answers that with a "whois:" line, but my code only looked for "refer:" (which IANA uses when asked about a full domain), so it never moved on to the registry. I fixed it to ask about the full domain and accept either line.
  - The second run still printed nothing, and the process names in the listening-ports table were still cut off, even though I'd fixed that too (lsof shortens names to 9 characters unless given +c 0). Both fixes were in the files, but the notebook was still using the old modules: Python keeps an imported module in memory, so replacing the file changes nothing until the kernel restarts. The saved output is from that run, so the owner column in the accuracy table still shows the cut-off names (ControlCe for ControlCenter).
  - While checking, I found that ICANN stopped requiring generic top-level domain registries such as .org to run WHOIS on port 43 from 28 January 2025, replacing it with RDAP, which returns JSON over HTTPS. So even fixed WHOIS code might get no answer. recon.py now falls back to RDAP, finding the right server from IANA's bootstrap file, but that hasn't run yet, so this report has no registration details for python.org.
- During the nmap scan, my test server printed a ConnectionResetError traceback. nmap's probes sometimes cut a connection off with a reset in the middle of a request, and Python's http.server prints a traceback when that happens. It's harmless, and could be silenced by overriding the handler's error method. I left it in the output because it shows how noisy -sV is compared with a plain connect.
- The concurrent scanner was slower than the sequential one on my own machine (0.06 s against 0.02 s for 1,024 ports). Closed ports on loopback answer instantly, so starting 100 threads costs more than it saves. Against scanme.nmap.org, where every probe waits for a round trip across the Atlantic, it was 47.6 times faster.
- Juice Shop wasn't running, so the headers audit covers my test server and the two versions of my Week 5 Flask page; I already audited Juice Shop's headers in Week 5. The Flask results came through Flask's test client, which doesn't add a Server header the way the real development server would, so the Flask columns can't show a version leak.

## 5. Going further
- Concurrent vs sequential scanning:

| target | sequential | concurrent | threads | speed-up | same result |
|---|---|---|---|---|---|
| 127.0.0.1, ports 1–1024 | 0.02 s | 0.06 s | 100 | 0.33 | yes |
| scanme.nmap.org, ports 1–100 | 14.28 s | 0.30 s | 50 | 47.58 | yes |

  scanme.nmap.org had ports 22 and 80 open and the other 98 closed, with none filtered. Threads help when each probe spends its time waiting for the network, not when the answer is instant.
- Banner grabbing and service names: covered in Tasks 3 and 4. The banners gave product and version details that the port registry couldn't, and in the AirPlay case that nmap didn't report either.
- Accuracy against ground truth: I scanned all 65,535 ports on 127.0.0.1 in 2.6 seconds and compared the result with netstat's list of listening sockets.
  - All 27 open ports matched, with none missed and no extra ones.
  - What was listening:
    - on all network interfaces, so reachable by anyone on my Wi-Fi: AirPlay Receiver (ControlCenter, ports 5000 and 7000), AMPDevice (49382, Apple's mobile device service) and rapportd (60846, Apple's device-to-device service)
    - on 127.0.0.1 only: Discord (6463), Adobe (15292), VS Code's helper (62854, 63251), my test server (8080), and 18 more Python ports (9000–9014, 63416, 63817, 63995). These are most likely the notebook kernels: each Jupyter kernel listens on five ports, so 9000–9014 would be three kernels.
  - netstat also lists IPv6 sockets for AirPlay and rapportd. My scanner only speaks IPv4, so a service listening only on IPv6 would be missed. There was none here, but it's a real blind spot.
- Security headers audit of my own local services:

| header | test server :8080 | Week 5 Flask, vulnerable | Week 5 Flask, fixed |
|---|---|---|---|
| Content-Security-Policy | missing | missing | pass |
| X-Content-Type-Options | missing | missing | pass |
| X-Frame-Options | missing | missing | pass |
| Referrer-Policy | missing | missing | pass |
| Permissions-Policy | missing | missing | missing |
| Cross-Origin-Opener-Policy | missing | missing | missing |
| Strict-Transport-Security | n/a (plain HTTP) | n/a | n/a |
| Server | leaks version (SimpleHTTP/0.6 Python/3.9.6) | – | – |

  My Week 5 fix passes the four headers I added. Permissions-Policy and Cross-Origin-Opener-Policy are the next ones to add.
- What the target saw: by comparing the test server's log before and after each step, I could see each technique from the defender's side. The connect scan logged nothing, the banner grab logged one HEAD request, and nmap -sV logged 8 requests, plus 4 error lines, in about 12 seconds.

## 6. Security analysis
### How these results feed vulnerability assessment
The scan found which services are running and, from the banners, which versions. The next phase checks those versions against known vulnerabilities:
- Python 3.9.6: both my banner grab and nmap read it from the test server. Python 3.9 reached end of life on 31 October 2025 (the final release was 3.9.25), so it no longer gets security fixes, and 3.9.6 is from 2021, years of fixes behind even that. Python's own documentation says http.server isn't meant for production. That makes it a finding about my development setup, not just the test server.
- AirTunes 960.13.25 on ports 5000 and 7000, listening on all interfaces: in 2025 Oligo Security disclosed the "AirBorne" AirPlay vulnerabilities, 23 flaws given 17 CVEs, including CVE-2025-24252, a zero-click remote code execution on Macs set to accept AirPlay from anyone on the same network. Apple fixed them in macOS Sequoia 15.4, and my Mac runs a newer version. The assessment step would confirm that, check the AirPlay Receiver setting, and recommend turning it off or limiting it to the current user when it isn't needed. A service I don't use, open to the whole Wi-Fi network, is attack surface for nothing.
- python.org: the staging and preview hostnames from the certificate logs are the first places a web scan (like Week 5's) would go, because test sites are often less protected than the main one. The TXT records list the services an attacker could pretend to be in a phishing email (Microsoft 365, Google Workspace), and the third parties whose own security now matters to the PSF.
- Missing headers on my local services feed straight into configuration findings, as in Week 5.

### Why pen testing is "not a magic bullet": what my scanner misses
- It only does TCP connects over IPv4. It has no UDP (DNS, SNMP and VPNs often live there) and no IPv6.
- It only sees what is reachable from where I scan. A firewall in the way turns everything behind it into "filtered" or invisible.
- Banners are often missing or deliberately false, and the registered port names were wrong for half the open ports.
- It doesn't log in, so anything behind authentication is untested, and it knows nothing about web application logic, business rules or how services are configured.
- It doesn't test for vulnerabilities at all, and exploitation, post-exploitation and pivoting are left out completely.
- It's a single snapshot: a service started tomorrow is missed.

A real engagement also needs agreed scope and rules of engagement, manual testing, social engineering and physical testing if they're in scope, risk ratings in the report, and a retest after fixes. The lecture's point is that the scan is where the thinking starts, not where it ends.

### Detection, and the trade-off between speed and stealth
My connect scan was fast and invisible in the web server's log, but every connection completed, so a firewall or intrusion detection system on the target would see a burst of connections from one address. nmap -sV gave more detail, but announced itself in the application log with requests no browser would send. A tester trades speed and detail against noise. On an authorised test that's usually fine, but in a red-team exercise testing the defenders, it would be the first thing that gets them caught.

### CIA
- Confidentiality: recon is mostly a confidentiality problem for the target. Version numbers, internal hostnames, suppliers and network layout all leak, and each one makes the next attack cheaper.
- Availability: aggressive scanning can overload fragile services, which is why scanme.nmap.org asks people not to hammer it. That's why I kept to ports 1–100, scanned twice (once each way) only to compare timings.
- Integrity: none of these techniques change anything, so integrity isn't directly affected.

### Ethics and legality
Every active step was against my own machine or a host whose owner publicly allows scanning, and python.org only got one normal web request. The lab sheet's warnings reflect the Computer Misuse Act 1990: scanning someone else's systems without authorisation can be unlawful even if nothing is damaged.

## 7. Reflection
What surprised me most was how much python.org gives away without anyone touching its servers:
- Its TXT records list the services it uses, from Microsoft 365 and Google to Twilio, OpenAI and Anthropic.
- Its SPF record names who can send email in its name.
- The certificate transparency logs listed 77 hostnames, including staging and preview sites that I'd never have found by browsing.
- One HEAD request showed nginx behind Varnish caches and named the data centres that served me.

None of it is a vulnerability on its own, but together it's a map: what to scan, who to impersonate in a phishing email, and which suppliers' security matters too. It also showed the limits of the sheet's own lookup. ipapi.co confidently placed python.org in San Francisco, when the address belongs to a CDN serving the site from all over the world.

Comparing my scanner with nmap made the lecture's "not a magic bullet" point concrete. My scanner was 470 times faster and found exactly the same open ports, and the accuracy check confirmed it missed nothing on my machine. But it would have told me port 5000 was "commplex-main", when it's AirPlay. nmap knew it was RTSP, yet missed the AirTunes version that my one-line HEAD request picked up. Neither tool would find a UDP service, an IPv6-only service, or anything behind a login. The detail also has a price: nmap's probes filled my server's log with requests no browser would make, while my connect scan left nothing there at all.

These results lead straight into vulnerability assessment. The scan found an end-of-life Python version and an AirPlay service open to my whole Wi-Fi network, from a family of software that had wormable zero-click flaws in 2025. Both are things I'd now check and fix, and the second is a setting I'd never have thought about. I also learned something about my own tooling from the WHOIS problem: an edited module does nothing until the kernel restarts, and a protocol I assumed was permanent, WHOIS, has been replaced by RDAP for most domains since 2025.

## References
- Networks and Systems Security (2026) Penetration testing lecture and Week 7 lab sheet. Goldsmiths, University of London.
- Lyon, G. (n.d.) Nmap Reference Guide: Port Scanning Techniques and Service and Version Detection. Available at: https://nmap.org/book/man.html
- Nmap Project (n.d.) scanme.nmap.org. Available at: http://scanme.nmap.org/
- Scarfone, K. et al. (2008) NIST SP 800-115, Technical Guide to Information Security Testing and Assessment. Available at: https://csrc.nist.gov/pubs/sp/800/115/final
- Laurie, B., Langley, A. and Kasper, E. (2013) Certificate Transparency. RFC 6962. Available at: https://www.rfc-editor.org/rfc/rfc6962
- ICANN (2025) ICANN Update: Launching RDAP; Sunsetting WHOIS, 27 January. Available at: https://www.icann.org/en/announcements/details/icann-update-launching-rdap-sunsetting-whois-27-01-2025-en
- Oligo Security (2025) AirBorne: Wormable Zero-Click Remote Code Execution in AirPlay Protocol. Available at: https://oligo.security/blog/airborne
- Python Software Foundation (2025) PEP 596 – Python 3.9 Release Schedule. Available at: https://peps.python.org/pep-0596/
- Computer Misuse Act 1990, c. 18. Available at: https://www.legislation.gov.uk/ukpga/1990/18