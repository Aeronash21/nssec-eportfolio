# Week 5 – Web Vulnerability Scanning

## 1. Aim
The lab uses Wapiti, an automated black-box scanner, to look for web vulnerabilities in a deliberately vulnerable application I'm allowed to test: OWASP Juice Shop, running on my own machine. I grouped the findings by type and severity, mapped them to the OWASP Top 10 (2021), verified them by hand, and wrote them up as a short pen-test report. To see the full cycle from vulnerability to fix, I also wrote a small vulnerable Flask page, scanned it, fixed it, and scanned it again.

## 2. Key concepts
- Zero trust input (lecture): all data from a user, whether form fields, URL parameters, cookies, headers or uploads, is untrusted, because the attacker controls the browser and can bypass any client-side check.
- How a black-box scanner decides something is vulnerable (crawl → inject → analyse): the scanner never sees the source code.
  - Crawl: it fetches the start page, follows links and forms within the scope, and builds a list of requests and the parameters each one accepts.
  - Inject: for every parameter, each attack module sends payloads designed to trigger a specific flaw, such as an HTML/JavaScript marker for XSS, a quote or a pair of true/false conditions for SQL injection, ../ sequences for path traversal, or shell separators for command injection.
  - Analyse response: it looks for evidence in what comes back, such as the payload reflected without encoding (XSS), a database error message or different pages for true and false conditions (SQLi), file contents like /etc/passwd (traversal), or missing security headers (misconfiguration).

  Because the scanner only judges from responses, it can be fooled both ways. A page that returns 200 for everything looks like a found file (false positive), and anything it can't reach or see in the raw HTML (JavaScript-only routes, logged-in areas, multi-step business logic, DOM XSS that only runs in the browser) is simply missed (false negative).
- Why context-aware encoding and parameterised queries are the primary fixes, rather than filtering "bad" characters: filtering is a blocklist, and blocklists are never complete. XSS can be written with mixed case (\<ScRiPt>, which is exactly what Wapiti sent), event handlers (\<img onerror=...>), javascript: URLs, or other encodings. Filtering also breaks legitimate input like the surname O'Brien. Both primary fixes remove the root cause, which is user data being treated as code.
  - A parameterised query sends the SQL and the data separately. The database compiles the query first and then slots the data into placeholders, so the data can never change the structure of the query, whatever characters it contains.
  - Context-aware output encoding turns the characters that are special in that particular output context into harmless text at the moment of output (< becomes &amp;lt; in an HTML body; quotes are escaped in an attribute; JavaScript and URLs each need their own rules), so the browser displays the input instead of running it.

  Input validation and a Content Security Policy are useful extra layers, but the lecture's advice is to never treat them as a replacement for encoding.
- Cross-site scripting (lecture): the attacker gets their own JavaScript to run in a victim's browser through a trusted site. Stored XSS is saved on the server and hits everyone who views the page (the most dangerous type). Reflected XSS comes back in the response to a crafted link. DOM-based XSS happens entirely in the browser's own JavaScript.
- SQL injection (lecture): data that ends up being executed as part of a database command, like the lecture's example ' OR '1'='1 in a password field.
- OWASP Top 10 (2021): the standard list of the most critical web application risks. XSS and SQLi both sit under A03 Injection, missing headers and leaky error messages under A05 Security Misconfiguration, cleartext HTTP under A02 Cryptographic Failures, and CSRF and IDOR under A01 Broken Access Control.
- Scope and authorisation: scanning a system without explicit permission is illegal under the Computer Misuse Act 1990, so a pen test always starts by defining what's in scope and who authorised it.

## 3. What I did
### Task 1 – Install Wapiti and record the version
- Wapiti needs Python 3.12–3.14. My project environment uses macOS's Python 3.9, so I installed Wapiti with pip into my separate Miniconda environment, which runs Python 3.13 (/opt/miniconda3/bin/wapiti). The notebook records every version, because someone repeating the test needs the same tools to get comparable results.
- Code: week5exercises.ipynb, section 1
- What the result shows: Wapiti 3.3.2, OWASP Juice Shop 20.5.0 (from /rest/admin/application-version), Docker 29.10.1 running through Colima 0.10.3, and Python 3.9.6 for the notebook itself.

### Task 2 – Set up a legal target
- Ran Juice Shop locally in Docker, published only on the loopback address: docker run --rm -d --name juice-shop -p 127.0.0.1:3000:3000 bkimminich/juice-shop. Docker Desktop wouldn't start on my Mac, so I used Colima (brew install colima docker, then colima start), a lightweight Docker runtime. Before scanning, I checked the app was really up with curl http://127.0.0.1:3000/rest/admin/application-version, which returned {"version":"20.5.0"}.
- What the result shows: the target is my own instance of an application OWASP built to be attacked for training, running on my own machine and only reachable at 127.0.0.1, so scanning it needs no one else's permission and can't affect anyone else. I deliberately didn't use the public demo instances in the lab sheet, because they're shared with other people and an automated scan could disrupt them.

### Task 3 – Run a scan with an HTML report
- Used wapiti --help and wapiti --list-modules to find the scope, time-limit, module and start-URL options. I ran two scans:
  - Default: Wapiti on its own, to see what it finds unaided.
  - Guided: adds the header, cookie and technology-fingerprinting modules (-m), plus a start URL for Juice Shop's product search API (-s). I knew about that endpoint from the app; the crawler can't find it because only JavaScript calls it.

  The guided scan was run once for the HTML report and once for JSON to analyse in the notebook:

```
wapiti -u http://127.0.0.1:3000/ --scope folder --max-scan-time 1200 --flush-session -f html -o reports/juiceshop-default-html

wapiti -u http://127.0.0.1:3000/ --scope folder -m "common,csp,http_headers,cookieflags,wapp" -s "http://127.0.0.1:3000/rest/products/search?q=apple" --max-scan-time 1200 --flush-session -f html -o reports/juiceshop-html
wapiti -u http://127.0.0.1:3000/ --scope folder -m "common,csp,http_headers,cookieflags,wapp" -s "http://127.0.0.1:3000/rest/products/search?q=apple" --max-scan-time 1200 -f json -o reports/juiceshop.json
```

  --scope folder keeps the scan inside the target, --max-scan-time 1200 caps it at 20 minutes, and --flush-session starts each scan fresh instead of resuming an old one.
- Code: reports/juiceshop-default-html and reports/juiceshop-html (HTML reports), reports/juiceshop.json
- What the result shows:

| Scan | Pages and forms found | Findings |
|---|---|---|
| Default (Wapiti on its own) | 8 | 2: CSP not set, no HTTPS redirect |
| Guided (extra modules + search API start URL) | 9 | 7: SQL injection, 2 server errors, 2 unencrypted-channel issues, CSP not set, Google Font API fingerprint |

  I ran both scans twice (11:09 and 11:13) and got identical results, so they're repeatable. The one extra start URL turned a clean-looking result into a critical finding.

### Task 4 – Review and categorise the findings
- loadWapiti() flattens Wapiti's JSON report into one row per finding. owaspCategory() maps each Wapiti category to the OWASP Top 10 (2021) by keyword (for example "SQL Injection" to A03, "Content Security Policy Configuration" to A05, "Unencrypted Channels" to A02). The notebook then groups the findings by OWASP category, type and severity, worst first.
- Code: week5exercises.ipynb, section 3
- What the result shows:

| OWASP 2021 | Finding | Severity (Wapiti) | Count | Location |
|---|---|---|---|---|
| A03 Injection | SQL Injection (DBMS: SQLite) | critical | 1 | /rest/products/search, parameter q |
| A05 Security Misconfiguration | Internal Server Error | high | 2 | /rest/products/search, parameter q (exec and file modules) |
| A02 Cryptographic Failures | Unencrypted Channels | medium | 1 | /rest/products/search (q sent over plain HTTP) |
| A02 Cryptographic Failures | Unencrypted Channels | low | 1 | / (no redirect to HTTPS) |
| A05 Security Misconfiguration | Content Security Policy Configuration | low | 1 | / (CSP not set) |
| A06 Vulnerable and Outdated Components | Fingerprint web technology | info | 1 | / (Google Font API) |

  Every finding of medium severity or above sits on the one API endpoint I seeded. The default crawl only reached the app's HTML shell, which produced nothing but configuration findings. The two server errors were caused by payloads from the command-execution and file-inclusion modules (for example a;exit(md5('w4p1t1_md5'));//). These payloads contain quotes, so they most likely broke the same SQL query as the injection; they look like symptoms of the SQL injection, not separate vulnerabilities.

### Task 5 – Manually verify findings
- Not done: the lab sheet's manual checks against Juice Shop itself, which were the DOM XSS in the search box, SQL injection in the login form, and replaying Wapiti's curl command for the SQL injection. The notebook prints Wapiti's curl commands (section 3) but doesn't run them. So the Juice Shop SQL injection rests on Wapiti's evidence plus my check below that the endpoint is real, and the manual proofs are for my own Flask page.
- Checked the scanner's findings myself instead of taking them on trust: Python requests against Juice Shop, and Flask's test client against both versions of my page.
- Code: week5exercises.ipynb, section 4 and the "going further" cells
- What the result shows:
  - Juice Shop SQL injection, checked for a false positive: Juice Shop is a single-page app and could return its home page for any path, so the notebook compared the flagged endpoint with the home page. /rest/products/search returned its own 26,963-byte response, not the home page, so the finding is on a real endpoint. Wapiti's evidence was the payload apple¿'"( (a quote and a bracket that break the SQL string), which produced an SQLite error, and the report gives a curl command to reproduce it.
  - Reflected XSS on my Flask page: Wapiti reported it on the vulnerable version. Sending the harmless payload \<script>alert(1)\</script> showed it coming back in the page completely unencoded, so a browser would run it. The fixed version returned it as &amp;lt;script&amp;gt;alert(1)&amp;lt;/script&amp;gt;, which a browser only displays as text.
  - SQL injection on my Flask page, which Wapiti missed: a single quote made the vulnerable /product leak "sqlite3.OperationalError: unrecognized token", 0 or 1=1 returned a product, and a UNION query displayed my own text "injected". The fixed version rejected all three with HTTP 400 "product id must be a number".

### Task 6 – The vulnerability classes found and their fixes
- SQL injection (A03): the attack makes input change the meaning of a database query. On Juice Shop, a quote in the search term broke out of the SQL string, and an attacker could extend that (for example with UNION SELECT) to read other tables. It works because the query is built by joining strings with input. Primary fix: parameterised queries, so data is always sent separately from the SQL. Least-privilege database accounts limit the damage if it happens anyway.
- Cross-site scripting (A03): the attack puts a script into input that the site later writes into a page, so it runs in the victim's browser with the site's trust, for example to steal session cookies. It works because the application writes untrusted input into HTML as if it were markup. Primary fix: context-aware output encoding (in my Flask fix, markupsafe's escape() turns < into &amp;lt;). A Content Security Policy is a second layer that blocks inline scripts even if one slips through.
- Missing security headers and leaky errors (A05): Juice Shop sends no Content-Security-Policy, and its search endpoint answers bad input with a 500 error. There's no single attack here. A missing CSP removes the browser's second line of defence against XSS, and detailed errors help an attacker refine an injection, as Wapiti's error-based SQL check showed. It happens because defaults weren't hardened. Primary fix: secure-by-default configuration, setting the headers centrally and catching errors so users get a generic error page.
- Unencrypted channels (A02): an attacker on the same network can read or change plain-HTTP traffic, including anything sent in URL parameters (Wapiti flagged the search term being sent in clear text). It works because HTTP has no encryption or integrity protection. Primary fix: serve everything over HTTPS and add HSTS, so browsers refuse to downgrade. On 127.0.0.1 the traffic never leaves my laptop, so here it's an accepted, low risk, which shows that the same finding can matter more or less depending on context.
- Technology fingerprinting (A06, informational): Wapiti identified Google Font API. It isn't a flaw in itself, but knowing the components helps an attacker look up known vulnerabilities. The fix is to keep components patched and avoid advertising versions. Juice Shop sends no Server or X-Powered-By header, which helps.

### Task 7 – Pen-test report: OWASP Juice Shop (local instance)

Scope and authorisation:
- Target: OWASP Juice Shop 20.5.0, running in Docker (Colima) at http://127.0.0.1:3000, owned and operated by me.
- Authorisation: self-authorised. It's a deliberately vulnerable training application on my own machine, and nothing outside localhost was scanned.
- Out of scope: any public or shared instance, the host operating system, and Docker/Colima itself.

Method and tools:
- Automated black-box scans with Wapiti 3.3.2: a default scan, plus a guided scan with extra modules and the search API as a start URL. The exact commands are in Task 3.
- Analysis of the JSON report in Python, with findings mapped to the OWASP Top 10 (2021).
- Manual verification with Python requests and Flask's test client, plus a security header check. The lab sheet's manual checks on Juice Shop itself (DOM XSS, login SQL injection, curl replay) weren't done; see Task 5.

Findings:

| ID | Finding | OWASP 2021 | Severity | Evidence | Remediation |
|---|---|---|---|---|---|
| F1 | SQL injection in product search | A03 Injection | Critical | GET /rest/products/search?q=apple¿'"( triggered an SQLite error (Wapiti sql module); confirmed a real endpoint, not a false positive | Use parameterised queries for the search; give the app's database user least privilege |
| F2 | Server errors on malformed search input | A05 Security Misconfiguration | High (Wapiti) | Payloads from the exec and file modules returned HTTP 500 on the same parameter, most likely the same broken query as F1 | Fix F1, then catch errors and return a generic message without database details |
| F3 | No Content-Security-Policy | A05 Security Misconfiguration | Low (Wapiti) | No CSP header on / (Wapiti csp module and my header check) | Add a strict CSP (default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'), ideally in report-only mode first |
| F4 | Plain HTTP, sensitive parameters in clear text | A02 Cryptographic Failures | Low / medium | No HTTPS redirect; the search term travels unencrypted | Serve over HTTPS with HSTS (accepted risk on localhost) |
| F5 | Technology fingerprint | A06 Vulnerable and Outdated Components | Info | Google Font API identified by the wapp module | Keep third-party components patched |

Risk:
- F1 is the most serious. Anyone who can reach the search box can change the database query, which could expose the whole database, including user accounts, so it's a critical risk to confidentiality and integrity. F2 makes F1 easier to exploit by revealing error details. F3 and F4 don't give direct access, but they remove protections (blocking injected scripts, encrypting traffic) that would matter on a real deployment.

Remediation, in priority order:
1. Parameterised queries throughout, starting with the product search.
2. Generic error handling, so database errors never reach the response.
3. A strict Content-Security-Policy, and context-aware output encoding in the Angular templates.
4. HTTPS with HSTS for any deployment beyond localhost.

Limitations of the scan:
- Wapiti doesn't run JavaScript by default, so on its own it reached only 8 pages and forms of a single-page app and found nothing injectable. The critical finding only appeared because I added the search API as a start URL.
- The scan was unauthenticated, so nothing behind the login was tested, and automated scanners can't test business logic (prices, coupons, access between users) or multi-step flows.
- Wapiti's terminal output (not saved) said the ssl module was skipped because sslscan isn't installed, which didn't matter for a plain-HTTP local target.
- Wapiti's ssrf module checks for results by contacting its own outside server (wapiti3.ovh), so even a scan of a local target sent a small amount of traffic off my machine. On a real engagement that would need to be agreed in advance or the module disabled (-m "-ssrf").
- A clean result from the default scan would have been badly misleading.

## 4. Problems and debugging
- pip install wapiti3 can't work in my project environment, because Wapiti needs Python 3.12–3.14 and the environment uses macOS's Python 3.9. I installed it into my Miniconda Python 3.13 environment instead, which keeps the scanner separate from the lab notebooks.
- Docker Desktop failed to start on my Mac, so I switched to Colima. These setup errors aren't in the saved outputs. Docker then failed to download the Juice Shop image with "error getting credentials ... docker-credential-desktop: executable file not found". Docker Desktop had left a "credsStore": "desktop" setting in ~/.docker/config.json pointing at a helper that only exists with Docker Desktop. Removing that entry fixed it, since Juice Shop is a public image and needs no login.
- My first scan reported 0 findings and crawled 0 pages, because the Juice Shop container had never started. Nothing was listening on port 3000, and Wapiti scanned an empty port without complaining. I discarded that report, so it isn't in the repository, and made a habit of checking that /rest/admin/application-version answers before scanning. Lesson: always check the target is reachable before trusting a clean scan result.
- My first "after" scan of the Flask page had exactly the same findings as the "before" scan and finished 3 seconds later. I'd run both Wapiti commands while the vulnerable server was still running, so the second scan never saw the fixed version. I stopped the server, restarted it with --fixed (the page title then says "fixed"), and scanned again. Only the corrected scan is saved (reports/vulnapp-after.json).
- After I replaced my Week 5 folder, every command started failing with "Operation not permitted", even ls on the reports folder and sudo chown. pwd showed my terminal was still inside the old Week 5 folder, which had been moved to the iCloud Drive Trash (~/Library/Mobile Documents/.Trash/Week 5). macOS protects the Trash, so access was refused even for sudo until Terminal had Full Disk Access, and my new scan reports had been written into the trashed copy (none of this is in the saved outputs). I copied them into the real folder and now start every terminal from the project folder.
- My first version of the notebook's parser expected Wapiti's severity levels as numbers. Wapiti 3.3.2 stores them as text ('1', '4') and writes the word 'None' when there's no parameter, so I convert both. It also hides repeats of the same finding and lists them under suppressed_findings; for example, reports/vulnapp-after.json records 12 more CSP alerts and 3 more unencrypted-channel alerts for the Flask "after" scan.
- Wapiti writes one report format per run, so the guided scan was run a second time with -f json. That run produced the same 7 findings as the HTML report (reports/juiceshop.json). Wapiti's terminal output, which I didn't save, said it had reused the saved session.
- Wapiti's output folder includes a file called report.html, but it's the unfilled template (full of ${...} placeholders). The real report is the separate file named after the target and date (127.0.0.1_3000_12012026_1113.html).
- Port 5000 is used by AirPlay Receiver on recent macOS, so my Flask test app listens on 127.0.0.1:8000 instead. It always runs with debug=False, because Flask's debug mode exposes the Werkzeug debugger, which allows code execution.
- In my fixed Flask version, the digit check blocks every injection before the database is reached, which hides whether the parameterised query works on its own. A separate test shows it does: the input 0 or 1=1 returns all three products through the string-built query, and nothing through the parameterised one.

## 5. Going further
- Vulnerable Flask page, fix, rescan: vulnapp.py has a reflected XSS (/search echoes q into the page) and an error-based SQL injection (/product builds its query with an f-string and shows the database error). Running it with --fixed switches on the fixes: escape() for the output, a parameterised query, a digit check on the id, generic errors, and security headers.
  - Manual proof (Flask test client): the vulnerable version reflected \<script>alert(1)\</script> unchanged, leaked "sqlite3.OperationalError: unrecognized token", returned the first product for 0 or 1=1, and displayed my own text "injected" through a UNION query. The fixed version encoded the script as &amp;lt;script&amp;gt; and rejected every injection with "product id must be a number" (HTTP 400), while normal lookups (id 3: blender, £49.00) still worked.
  - Wapiti before and after (5 pages and forms each):

| Finding | Vulnerable version | Fixed version | OWASP 2021 |
|---|---|---|---|
| Reflected Cross Site Scripting (/search, q) | 1 (medium) | 0 | A03 Injection |
| SQL Injection (/product, id) | 0 (missed) | 0 | A03 Injection |
| Internal Server Error (/product, id) | 5 (high) | 0 | A05 Security Misconfiguration |
| Clickjacking Protection (no X-Frame-Options) | 1 (low) | 0 | A05 Security Misconfiguration |
| MIME Type Confusion (no X-Content-Type-Options) | 1 (low) | 0 | A05 Security Misconfiguration |
| Content Security Policy Configuration | 1 (low): CSP not set | 3 (2 medium, 1 low): object-src not strict enough, base-uri missing, form-action missing | A05 Security Misconfiguration |
| Unencrypted Channels | 2 | 2 | A02 Cryptographic Failures |

  - The rescan confirmed the fix. The XSS, all five server errors and the two missing-header findings disappeared, and only plain HTTP remains, as expected on localhost. Wapiti found it straight away on the vulnerable version by injecting \<ScRiPt>alert('w82chgwiqe')\</ScRiPt> and seeing it come back unencoded.
  - It missed the SQL injection in the vulnerable version, even though five modules (xss, exec, file, sql and ssrf) attacked the id parameter; it only reported five server errors. Wapiti fills empty form fields with the word "default", and default is an SQL keyword, so its baseline request (/product?id=default) already failed with "sqlite3.OperationalError: near "default": syntax error". With every response a 500, its error-based and true/false comparisons had no normal page to compare against. The scanner noticed something was wrong, but only a human following up on the errors finds the injection.
  - The CSP count went up after the fix, which is a good sign. Once a policy existed, Wapiti could check what it actually allows, instead of just reporting that it was missing. My policy (default-src 'self'; frame-ancestors 'none') leaves object-src to the default and doesn't set base-uri or form-action, which don't fall back to default-src. Adding object-src 'none'; base-uri 'none'; form-action 'self' would close those gaps. The scanner was useful for checking the quality of my fix, not just its presence.

- Security headers: checked the headers Juice Shop sends against what each one is for.

| Header | Juice Shop | Purpose |
|---|---|---|
| Content-Security-Policy | missing | Limits where scripts, styles and frames can load from, so injected scripts are blocked |
| Strict-Transport-Security | missing | Tells browsers to only use HTTPS (only meaningful over HTTPS, so not applicable on local http) |
| X-Content-Type-Options | nosniff | Stops browsers guessing a file's type and running it as script |
| X-Frame-Options | SAMEORIGIN | Stops other sites framing the page (clickjacking) |
| Referrer-Policy | missing | Controls how much of the URL is sent to other sites |
| Permissions-Policy | payment=(self) | Restricts browser features; here only the site itself may use the payment API |
| Access-Control-Allow-Origin | * | CORS: any website may read the API's responses (without the user's cookies) |
| Server / X-Powered-By | not sent | Would leak software versions; not sending them is good practice |

  Juice Shop gets the anti-clickjacking and anti-sniffing headers right, which is why Wapiti didn't report those, unlike on my vulnerable Flask page. But it has no CSP, which matters most for an app with known XSS flaws, and its wildcard CORS policy lets any site read its public API data. My fixed Flask version sends Content-Security-Policy, X-Content-Type-Options, X-Frame-Options and Referrer-Policy, and the vulnerable one sends none of them.

## 6. Security analysis
### Strengths and limitations of automated scanning
- Strengths: once Wapiti could reach the search API, it found a critical SQL injection in about a minute, with a ready-made curl command to reproduce it, and it gave identical results when run twice. It caught the reflected XSS on my Flask page immediately, and on the rescan it went beyond "is there a CSP" to point out exactly what my CSP still allowed. That makes it good for coverage, consistency and regression testing.
- Limitations: it only knows what it crawled and only judges from responses. On its own it reached 8 pages and forms of Juice Shop and reported nothing more serious than a missing header, on an app built to be full of vulnerabilities. On my Flask page it attacked a vulnerable parameter with five modules and still didn't recognise the SQL injection, because its own default form value broke the query first. It also can't log in, follow business logic, run the app's JavaScript (so DOM XSS is invisible), or chain findings together.

### CIA
- Confidentiality: the SQL injection could expose the database, and XSS could steal session cookies or page content from a victim's browser. Plain HTTP exposes everything in transit.
- Integrity: SQL injection can change or delete records, and XSS can perform actions as the victim.
- Availability: injected queries and aggressive scanning can overload a server. That's one reason the scans were time-limited and only run against a local instance.

### What an attacker could still do
- Exploit what the scanner missed: drive Juice Shop in a browser, proxy the traffic through ZAP or Burp, and attack the REST API directly. That's how Juice Shop's known login SQL injection and the DOM XSS in its search box are found, since neither can be reached by crawling raw HTML. I didn't test either (Task 5).
- Turn F1 into data theft: with error messages to guide them, an attacker can refine the injection until it returns other tables.
- Chain findings, for example using XSS (made easier by the missing CSP) to steal an admin's session and then the admin's access to everything else.

### Design principles that would have prevented the findings
- Security by design: building the data layer on parameterised queries and the templates on automatic output encoding from the start would rule out whole classes of injection, instead of patching them one at a time.
- Security by default: a strict CSP, HTTPS, generic error pages and no version banners should be the default configuration, not something added later.
- Complete mediation: checking authorisation on every request, which is what prevents IDOR and the other access-control flaws in A01.
- Least privilege: a database account that can only read the tables it needs limits what a successful SQL injection can reach.
- Defence in depth: encoding as the fix, plus input validation and a CSP as extra layers, as in my fixed Flask version.

## 7. Reflection
The scanner missed almost everything on its own. Its default scan reached 8 pages and forms of Juice Shop and reported only a missing CSP and plain HTTP, even though Juice Shop is built to be full of vulnerabilities. That's because of how it works: Wapiti crawls raw HTML, while Juice Shop builds almost everything in JavaScript and talks to a REST API, so most of the attack surface never reached the inject and analyse stages. When I added one API endpoint as a start URL, the same tool found a critical SQL injection in about a minute. A human tester would carry on the same way: use the application in a browser through an intercepting proxy, map every API call it makes, log in, and test those requests one by one, including the login form and the search box's DOM XSS, which no amount of crawling raw HTML would reach. I didn't get as far as those checks myself, which is the next step for this week.

This is exactly the pen-testing lecture's point that tools are not a magic bullet. The scanner is excellent at speed, coverage and repeatability, and my Flask rescan was a quick, convincing way to prove a fix. But its output only means something with a human interpreting it. On my own Flask page it attacked the vulnerable id parameter with five modules and still didn't report the SQL injection, only five server errors, because its default form value broke the query first. It took reading those errors to find a flaw I could exploit with 0 or 1=1 in seconds. My very first "clean" scan was the clearest lesson of all: it reported nothing because the target wasn't even running.

Most of the findings come down to OWASP principles from the lecture being skipped. Security by design (parameterised queries and automatic output encoding from the start) would have prevented both injection flaws. Security by default would have given Juice Shop a CSP and generic error pages. Least privilege would limit what a successful injection could reach, and complete mediation is what stops access-control flaws like IDOR. Fixing my own page showed how small the fix is when it's done at the right layer, one escape() call and one placeholder. The rescan also showed that a fix needs checking: my first CSP was better than none but still left gaps for Wapiti to point out.

## References
- OWASP (2021) OWASP Top 10:2021. Available at: https://owasp.org/Top10/
- OWASP (n.d.) Cross Site Scripting Prevention Cheat Sheet. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html
- OWASP (n.d.) SQL Injection Prevention Cheat Sheet. Available at: https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
- OWASP (n.d.) Content Security Policy Cheat Sheet. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html
- OWASP (n.d.) HTTP Headers Cheat Sheet. Available at: https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html
- OWASP (n.d.) OWASP Juice Shop. Available at: https://owasp.org/www-project-juice-shop/
- Wapiti (n.d.) Wapiti web vulnerability scanner. Available at: https://wapiti-scanner.github.io/
- Colima (n.d.) Container runtimes on macOS with minimal setup. Available at: https://github.com/abiosoft/colima
- Computer Misuse Act 1990, c. 18. Available at: https://www.legislation.gov.uk/ukpga/1990/18