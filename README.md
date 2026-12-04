# Networks and Systems Security – ePortfolio

**Alfred Osagiede** · 2026

This repository is my ePortfolio for Networks and Systems Security. It is organised as a weekly log of the module's practical labs, moving from Python foundations and hybrid encryption through authentication, malware detection and web vulnerability scanning to static analysis, penetration testing, and IoT and cloud security. Each week's folder contains my code, evidence that it ran, the problems I hit and how I solved them, an analysis of the security trade-offs involved, and a reflection on what I learnt.

## Weekly log

| Week | Topic | What I built | Key skills | Entry |
|---|---|---|---|---|
| 1 | Python foundations and data analysis | Lab exercises in Jupyter, a password strength checker (plus a NIST 800-63B-4 style blocklist check), a Caesar cipher with a brute-force cracker, Hangman, and a pandas analysis of the UCI student dataset | Python basics (types, conditions, loops, functions), input validation, pandas and matplotlib, brute-force attacks | [Open](Week%201/) |
| 2 | Hybrid encryption (RSA + AES) | RSA + AES sender and receiver over TCP, a toy RSA example, then an improved version with AES-GCM, RSA-PSS signatures, length-prefixed JSON instead of pickle, and passphrase-protected keys | RSA/OAEP, AES modes, sockets, Wireshark, X.800 analysis, tamper testing | [Open](Week%202/) |
| 3 | Authentication: passwords, hashing and 2FA | A password meter with entropy estimates, MD5/SHA-256/bcrypt comparison, salt and pepper demo, TOTP 2FA and a complete login system, plus a bcrypt cost benchmark, Have I Been Pwned breach screening and Argon2id | Password hashing (bcrypt, Argon2id), salting and peppering, TOTP, k-anonymity, NIST SP 800-63B-4 | [Open](Week%203/) |
| 4 | Malware: integrity monitoring and worms | SHA-256 baseline that caught a same-size, timestamp-reset edit a metadata check missed; signature scanner tested on labelled samples (sheet patterns: precision 0.17, recall 0.2) with improved patterns and a heuristic score; worm simulation of scan rate, local-subnet scanning and containment; connection and integrity monitor; HMAC-signed baseline, auto-restore and watch mode | Hashing and integrity, signature vs heuristic vs behavioural detection, false positives and negatives, worm propagation, HMAC, defence in depth | [Open](Week%204/) |
| 5 | Web vulnerability scanning | Default vs guided Wapiti scans of a local OWASP Juice Shop (the guided scan found a critical SQL injection the default one missed), findings mapped to the OWASP Top 10 (2021), manual verification and a pen-test style report, plus a deliberately vulnerable Flask page scanned, fixed and rescanned, and a security header check | Black-box scanning, OWASP Top 10, XSS and SQL injection fixes, security headers, pen-test reporting | [Open](Week%205/) |
| 6 | Static analysis of a Windows executable | Hashing and avalanche demo, ASCII vs UTF-16LE strings, PE structure and section entropy with pefile, YARA rules tested for true and false positives, and an integrated triage pipeline with IOC extraction and JSON batch output | Static triage, PE format, entropy, YARA, IOCs, threat intelligence lookups | [Open](Week%206/) |
| 7 | Pen-testing recon and scanning | Passive recon of python.org (DNS, TXT vendor clues, 77 subdomains from certificate logs) and a black box header check; TCP connect scanner with a known open port, banner grabbing and service names; comparison with nmap -sV; methodology mapping; concurrent scanning (47.6x faster on a real network), a 27-port accuracy check against netstat, and a security-headers audit | Pen-test phases, passive vs active recon, connect vs SYN scans, service detection, detection and noise, Computer Misuse Act | Open |
| 8 | IoT and cloud security | | | [Open](week-08-iot-cloud/) |
| – | Career readiness | Three London graduate adverts (Jane Street, Revolut, ThreatAware) chosen to match my Traffic Analyser side project, company research, a skills-gap table linked to portfolio weeks, a four-week development plan and a UKCSC/CyBOK mapping | Career planning, skills-gap analysis, CIA applied to real employers | [Open](Career%20Readiness/) |

## Highlights: going beyond the lab sheets

- **Week 1:** showed that the lab sheet's "strong" example `Pa$$word123` passes its composition rules but fails a NIST SP 800-63B-4 style blocklist check, and broke the Caesar cipher automatically by brute force with word scoring ([evidence](Week%201/week1exercises.ipynb)).
- **Week 2:** showed that the lab's AES-CFB lets an attacker turn "pay alice 100" into "pay alice 900" without the key, and that `pickle.loads()` runs attacker-supplied code. Then fixed both with AES-GCM, RSA-PSS signatures and length-prefixed JSON, and tested the new receiver against tampered messages ([evidence](Week%202/week2exercises.ipynb)).
- **Week 3:** found that my own password meter rated the breached `MyP@ssw0rd` "strong" and rejected a 26-character passphrase, then built a NIST SP 800-63B-4 style check (length plus Have I Been Pwned screening via the k-anonymity API) that reverses both decisions; benchmarked bcrypt cost 10–14 to choose a cost for a ~250 ms login ([evidence](Week%203/week3exercises.ipynb)).
- **Week 4:** showed that an attacker who edits the baseline CSV can hide an infection from a plain integrity checker, and that signing the baseline with an HMAC detects the tampering straight away ([evidence](Week%204/week4exercises.ipynb)).
- **Week 5:** showed that Wapiti on its own reported only a missing header on Juice Shop, but found a critical SQL injection once pointed at the REST API; wrote a vulnerable Flask page, fixed it with output encoding and a parameterised query, and rescanned to prove the fix, which also exposed a SQL injection Wapiti had missed and gaps in my own CSP ([evidence](Week%205/week5exercises.ipynb)).
- **Week 6:** built `triage.py`, a static triage pipeline (hashes, strings, IOCs validated with `ipaddress`, and PE structure, entropy, imports, YARA, JSON batch output) ([evidence](Week%206/week6exercises.ipynb)).
- **Week 7:** my scanner and nmap found the same open ports, but the port registry called AirPlay "commplex-main". nmap identified it as RTSP, and my banner grab exposed an AirTunes version on a service listening to my whole Wi-Fi network, which I then checked against the 2025 AirBorne vulnerabilities (evidence).
- **Career readiness:** matched three London graduate roles to my Traffic Analyser project, mapped them to UK Cyber Security Council specialisms and CyBOK, and found that Security Operations & Incident Management is my weakest area, so my four-week plan targets it with free PCAP and Boss of the SOC investigations ([evidence](Career%20Readiness/)).

## Overall evaluation

<Written at the end: the themes across the weeks, what the labs taught you about network and system security, trade-offs you kept running into, and what you'd do next.>

## How to run the code

```bash
git clone https://github.com/Aeronash21/nssec-eportfolio.git
cd nssec-eportfolio
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook
```

- **Week 1:** `Intro_to_Python.ipynb` needs `student-mat.csv` (UCI Student Performance dataset, `;`-separated) in the `Week 1` folder. Several cells use `input()`/`getpass()`, so Jupyter will pause and wait for you to type.
- **Week 2:** private keys are git-ignored (`*.pem`), so generate them first. From the `Week 2` folder run `python3 generateKeys.py`, then `python3 receiver.py` in one terminal and `python3 sender.py` in another. For the improved version run `python3 securekeys.py`, then `python3 securereceiver.py` and `python3 securesender.py` (add `--tamper` to test tamper detection). `week2exercises.ipynb` runs on its own and makes its own keys.
- **Week 5:** Wapiti needs Python 3.12+, so install it in a separate Python 3.12+ environment (I used Miniconda's Python 3.13: `pip install wapiti3`; `pipx install wapiti3 --python python3.13` also works). Start a Docker runtime (Docker Desktop, or `brew install colima docker` then `colima start`), then Juice Shop with `docker run --rm -d --name juice-shop -p 127.0.0.1:3000:3000 bkimminich/juice-shop`, and check `curl http://127.0.0.1:3000/rest/admin/application-version` answers before scanning. The notebook needs `flask`, `requests` and `pandas`. The test app runs with `python3 vulnapp.py` (or `--fixed`) on 127.0.0.1:8000.
- **Week 7:** needs the nmap program as well as the Python wrapper: brew install nmap, then pip install -r requirements.txt (which includes python-nmap). If you edit recon.py or scanner.py, restart the notebook kernel, because Python keeps the old module in memory.

## Ethics and safety

All practical work was carried out on systems I own or on targets built for security testing, in line with the module's ethics guidance and the UK Computer Misuse Act 1990.

- **Scanning (Weeks 5 and 7):** port scans were run only against my own machine (`127.0.0.1`). Web vulnerability scans with Wapiti were run only against deliberately vulnerable training apps (<OWASP Juice Shop running locally in Docker / my own Google Gruyere instance>), never against public websites.
- **Malware analysis (Week 6):** analysis was static only. The file examined, `Procmon.exe` from Microsoft Sysinternals, is a legitimate signed tool and was never executed. Reputation checks were done by hash lookup rather than by uploading files.
- **Worm simulation (Week 4):** the simulation is confined to <a test folder on my own machine / an in-memory model> and makes no network connections.
- **Secrets:** private keys and TOTP secrets are excluded from the repository by `.gitignore`. Any keys or passwords shown in screenshots are throwaway test values created for the labs.
- **Data:** the Week 1 dataset is a public, anonymised research dataset.
- **Passwords in notebooks:** the Week 1 password checker reads input with `getpass`, so no real password is displayed or saved in notebook outputs. Only made-up test passwords appear in the code.
- **Week 2:** all traffic stayed on `localhost`. The keys are throwaway test keys, kept out of the repo by `.gitignore`. The pickle demonstration uses a harmless `print()` call, not a real command.
- **Week 3:** all test passwords are made up for the lab. The pepper is read from an environment variable and never written into code or notebook output. The TOTP secret is printed only in masked form, and its QR code is git-ignored and kept out of the repo. The Have I Been Pwned check sends only the first 5 characters of each password's SHA-1 hash.
- **Worm simulation (Week 4):** the simulation is an in-memory model made of random numbers (wormsim.py) and makes no network connections. The "malicious" samples are inert text files that stop themselves if run, and the scanner only reads them. The connection monitor was tested only with connections from my notebook to itself on 127.0.0.1.
- **Week 5:** only my own local Juice Shop (bound to 127.0.0.1) and my own Flask page were scanned; I didn't scan the shared public demo instances. The vulnerable Flask page only listens on 127.0.0.1 with debug mode off. Manual XSS checks used a harmless `alert(1)` payload. Wapiti's SSRF module contacts its own server (wapiti3.ovh) to collect results, so it can be disabled with `-m "-ssrf"` where outside traffic isn't allowed.
- **Week 6:** the only sample is Process Monitor, a benign, Microsoft-signed tool downloaded from the official page; it was analysed statically and never needed to run. The binaries are git-ignored, not redistributed. VirusTotal was searched by hash only, so no file was uploaded.
- **Reconnaissance and scanning (Week 7):** domain lookups used public DNS, certificate transparency logs and IP lookup data, plus one normal HTTP request to python.org to read its headers. Port scans were limited to my own machine and one 100-port scan of scanme.nmap.org, which the Nmap project allows anyone to scan.

## Third-party tools and libraries

Lab tasks and any starter code come from the module's weekly lab sheets. Where I built on provided code, that week's entry says so. Everything else in the week folders (code, write-ups and improvements) is my own work unless stated.

| Tool / library | Week | What I used it for |
|---|---|---|
| Python 3 standard library (`socket`, `hashlib`, `os`, `re`, `pickle`, …) | 1–7 | Networking, hashing, file handling, pattern matching |
| Jupyter Notebook | 1+ | Running and documenting code with outputs |
| pandas, matplotlib | 1 | Data analysis and charts |
| UCI Student Performance dataset (Cortez & Silva, 2008) | 1 | Dataset for the analysis exercise |
| cryptography (pyca) | 2 | RSA key pairs and AES encryption |
| Wireshark | 2 | Capturing and inspecting the sender-receiver traffic |
| bcrypt | 3 | Salted, slow password hashing |
| pyotp, qrcode, Pillow | 3 | TOTP two-factor codes and QR enrolment |
| argon2-cffi | 3 | Argon2id comparison with bcrypt |
| Have I Been Pwned Pwned Passwords API | 3 | Breach screening with k-anonymity |
| Wapiti | 5 | Web vulnerability scanning |
| OWASP Juice Shop, Docker (Colima) | 5 | Deliberately vulnerable scan target, run locally on 127.0.0.1 |
| Flask, MarkupSafe | 5 | Vulnerable and fixed test page |
| pefile | 6 | Parsing Windows PE headers, sections and imports |
| VirusTotal | 6 | Hash reputation lookup |
| YARA (yara-python) | 6 | Writing and running signature rules |
| Procmon.exe (Microsoft Sysinternals) | 6 | Sample file for static triage |
| requests | 7 | Reading HTTP response headers |
| ipapi.co | 7 | IP and domain information lookup |
| Nmap, python-nmap | 7 | Port and service scanning |
| <add whatever you use in Week 8> | 8 | |

## Use of AI tools

I used generative AI in an assistive role, as permitted by the module's guidance:

- **Claude (Anthropic)**:
  - **Research:** finding and explaining sources on topics such as NIST SP 800-63B-4 and ITU-T X.800. I checked every claim against the original sources listed in each week's References before using it.
  - **Repository setup:** instructions for Git, VS Code and Python virtual environments, and a starting folder structure and README template.
  - **Writing support:** first drafts of this README's introduction, ethics and safety, and third-party sections, which I then further edited and checked for accuracy.
  - **Feedback:** reviewing my weekly entries against the marking criteria. I made all resulting changes myself.

All code, testing, analysis and reflections in the weekly entries are my own work.