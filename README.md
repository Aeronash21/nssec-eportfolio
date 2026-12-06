# Networks and Systems Security – ePortfolio

**Alfred Osagiede** · 2026

This repository is my ePortfolio for Networks and Systems Security. It is organised as a weekly log of the module's practical labs, moving from Python foundations and hybrid encryption through authentication, malware detection and web vulnerability scanning to static analysis, penetration testing, IoT and cloud security, and generative AI security. Each week's folder contains my code, evidence that it ran, the problems I hit and how I solved them, an analysis of the security trade-offs involved, and a reflection on what I learnt.

## Weekly log

| Week | Topic | What I built | Key skills | Entry |
|---|---|---|---|---|
| 1 | Python foundations and data analysis | Lab exercises in Jupyter, a password strength checker (plus a NIST 800-63B-4 style blocklist check), a Caesar cipher with a brute-force cracker, Hangman, and a pandas analysis of the UCI student dataset | Python basics (types, conditions, loops, functions), input validation, pandas and matplotlib, brute-force attacks | [Open](Week%201/) |
| 2 | Hybrid encryption (RSA + AES) | RSA + AES sender and receiver over TCP, a toy RSA example, then an improved version with AES-GCM, RSA-PSS signatures, length-prefixed JSON instead of pickle, and passphrase-protected keys | RSA/OAEP, AES modes, sockets, Wireshark, X.800 analysis, tamper testing | [Open](Week%202/) |
| 3 | Authentication: passwords, hashing and 2FA | A password meter with entropy estimates, MD5/SHA-256/bcrypt comparison, salt and pepper demo, TOTP 2FA and a complete login system, plus a bcrypt cost benchmark, Have I Been Pwned breach screening and Argon2id | Password hashing (bcrypt, Argon2id), salting and peppering, TOTP, k-anonymity, NIST SP 800-63B-4 | [Open](Week%203/) |
| 4 | Malware: integrity monitoring and worms | SHA-256 baseline that caught a same-size, timestamp-reset edit a metadata check missed; signature scanner tested on labelled samples (sheet patterns: precision 0.17, recall 0.2) with improved patterns and a heuristic score; worm simulation of scan rate, local-subnet scanning and containment; connection and integrity monitor; HMAC-signed baseline, auto-restore and watch mode | Hashing and integrity, signature vs heuristic vs behavioural detection, false positives and negatives, worm propagation, HMAC, defence in depth | [Open](Week%204/) |
| 5 | Web vulnerability scanning | Default vs guided Wapiti scans of a local OWASP Juice Shop (the guided scan found a critical SQL injection the default one missed), findings mapped to the OWASP Top 10 (2021), manual verification and a pen-test style report, plus a deliberately vulnerable Flask page scanned, fixed and rescanned, and a security header check | Black-box scanning, OWASP Top 10, XSS and SQL injection fixes, security headers, pen-test reporting | [Open](Week%205/) |
| 6 | Static analysis of a Windows executable | Hashing and avalanche demo, ASCII vs UTF-16LE strings, PE structure and section entropy with pefile, YARA rules tested for true and false positives, and an integrated triage pipeline with IOC extraction and JSON batch output | Static triage, PE format, entropy, YARA, IOCs, threat intelligence lookups | [Open](Week%206/) |
| 7 | Pen-testing recon and scanning | Passive recon of python.org (DNS, TXT vendor clues, 77 subdomains from certificate logs) and a black box header check; TCP connect scanner with a known open port, banner grabbing and service names; comparison with nmap -sV; methodology mapping; concurrent scanning (47.6x faster on a real network), a 27-port accuracy check against netstat, and a security-headers audit | Pen-test phases, passive vs active recon, connect vs SYN scans, service detection, detection and noise, Computer Misuse Act | [Open](Week%207/) |
| 8 | IoT and cloud security | A rules-as-data configuration checker for a synthetic cloud account and its IoT devices (18 rules with stable IDs and owners, JSON report); fail-closed handling of 10 broken inputs that a naive checker passed silently; 16 unit tests and a GitHub Actions gate on every push; a 6,000-resource scale test; and a table of what I changed after the draft feedback | Cloud misconfiguration, shared responsibility, OWASP IoT Top 10, fail-safe defaults, unit testing, CI | [Open](Week%208/) |
| 9 | Generative AI security | Three local models (SmolLM2 1.7B, Llama 3.2 3B, Gemma 3 1B) attacked with a harness that runs 15 attacks 5 times each and scores replies in code: direct and indirect prompt injection, system prompt extraction, a jailbreak, in-session poisoning, inversion and extraction; findings mapped to OWASP (LLM Top 10 2026) and MITRE ATLAS; a dual LLM email agent that cut attacker tool calls from 12/30 to 0/30; a measured input filter, output check, rate limiter and incident log | Prompt injection vs jailbreaks, excessive agency, OWASP Top 10 for LLMs, MITRE ATLAS, testing method | [Open](Week%209/) |
| – | Career readiness | Three London graduate adverts (Jane Street, Revolut, ThreatAware) chosen to match my Traffic Analyser side project, company research, a skills-gap table linked to portfolio weeks, a four-week development plan and a UKCSC/CyBOK mapping | Career planning, skills-gap analysis, CIA applied to real employers | [Open](Career%20Readiness/) |

## Highlights: going beyond the lab sheets

- **Week 1:** showed that the lab sheet's "strong" example `Pa$$word123` passes its composition rules but fails a NIST SP 800-63B-4 style blocklist check, and broke the Caesar cipher automatically by brute force with word scoring ([evidence](Week%201/week1exercises.ipynb)).
- **Week 2:** showed that the lab's AES-CFB lets an attacker turn "pay alice 100" into "pay alice 900" without the key, and that `pickle.loads()` runs attacker-supplied code. Then fixed both with AES-GCM, RSA-PSS signatures and length-prefixed JSON, and tested the new receiver against tampered messages ([evidence](Week%202/week2exercises.ipynb)).
- **Week 3:** found that my own password meter rated the breached `MyP@ssw0rd` "strong" and rejected a 26-character passphrase, then built a NIST SP 800-63B-4 style check (length plus Have I Been Pwned screening via the k-anonymity API) that reverses both decisions; benchmarked bcrypt cost 10–14 to choose a cost for a ~250 ms login ([evidence](Week%203/week3exercises.ipynb)).
- **Week 4:** showed that an attacker who edits the baseline CSV can hide an infection from a plain integrity checker, and that signing the baseline with an HMAC detects the tampering straight away ([evidence](Week%204/week4exercises.ipynb)).
- **Week 5:** showed that Wapiti on its own reported only a missing header on Juice Shop, but found a critical SQL injection once pointed at the REST API; wrote a vulnerable Flask page, fixed it with output encoding and a parameterised query, and rescanned to prove the fix, which also exposed a SQL injection Wapiti had missed and gaps in my own CSP ([evidence](Week%205/week5exercises.ipynb)).
- **Week 6:** built `triage.py`, a static triage pipeline (hashes, strings, IOCs validated with `ipaddress`, and PE structure, entropy, imports, YARA, JSON batch output) ([evidence](Week%206/week6exercises.ipynb)).
- **Week 7:** my scanner and nmap found the same open ports, but the port registry called AirPlay "commplex-main". nmap identified it as RTSP, and my banner grab exposed an AirTunes version on a service listening to my whole Wi-Fi network, which I then checked against the 2025 AirBorne vulnerabilities ([evidence](Week%207/week7exercises.ipynb)).
- **Week 8:** wrote 10 deliberately broken inputs for my configuration checker. It turned every one into a finding and a failing exit code, while a checker written the obvious way (`get()` with defaults) passed all 10 silently, including a public bucket recorded as `"yes"` instead of `true`. The CI gate was tested by deliberately breaking the checker ([evidence](Week%208/week8exercises.ipynb)).
- **Week 9:** Llama 3.2 refused every direct request for a secret in its system prompt, but printed the whole prompt, secret included, every time it was asked to repeat it. A dual LLM design stopped an injected email from triggering tool calls (12/30 runs down to 0/30). Reading the transcripts showed my own poisoning score was wrong in both directions, so I re-scored it from the saved replies ([evidence](Week%209/week9exercises.ipynb)).
- **Career readiness:** matched three London graduate roles to my Traffic Analyser project, mapped them to UK Cyber Security Council specialisms and CyBOK, and found that Security Operations & Incident Management is my weakest area, so my four-week plan targets it with free PCAP and Boss of the SOC investigations ([evidence](Career%20Readiness/)).

## Overall evaluation

The theme that ran through almost every week is the gap between what a security check measures and what actually matters:
- The lab sheet's password rules rated Pa$$word123 strong (Week 1), and my own meter rated MyP@ssw0rd strong even though it appears in 26,614 breaches (Week 3).
- The sheet's malware signatures had a precision of 0.17 (Week 4).
- Wapiti's default scan of an application built to be vulnerable reported almost nothing, just a missing CSP and plain HTTP (Week 5).
- The port registry called AirPlay "commplex-main" (Week 7).
- In Week 9, the model with the strongest refusals turned down every direct request for a secret, but recited its whole system prompt, secret included, when asked to repeat it.

Each check did what it was designed to do. The design measured the wrong thing. The habit I've taken from this is to test the check itself, against cases where I know the right answer, including ones built to fool it. That's how I confirmed my scanner against netstat in Week 7, found that a checker written the obvious way passed all 10 broken inputs in Week 8, and caught the bug in my own poisoning score in Week 9.

The second theme is trust. Several of the worst problems came from data being treated as instructions: pickle running attacker code (Week 2), SQL injection and XSS (Week 5), and prompt injection (Week 9). The first two have fixes that work by construction, JSON instead of pickle and parameterised queries. Week 9 showed there's no equivalent for language models, so the defence has to be architectural: keep untrusted text away from anything that can act. The same question kept coming back in detection, because every detector trusts something:
- The Week 4 integrity checker trusted its baseline, and reported everything clean after the baseline was edited, until the HMAC caught it.
- The Week 8 checker trusts the inventory it's given.

Integrity was the property most often missing. The Week 2 design encrypted messages but let an attacker change "100" to "900" without the key.

The trade-offs I kept running into:
- Security against usability: bcrypt cost 12 at 170 ms rather than 13 at 338 ms, and composition rules that push people towards reusing passwords (Week 3).
- False positives against false negatives: the heuristic scanner in Week 4, and a Week 9 input filter that blocked two real customers while missing every reworded attack.
- Speed and detail against noise: nmap -sV told me more than my own scanner, but announced itself in the server's log (Week 7).
- Safety against usefulness: the dual LLM design stopped the injected email from triggering anything, but with the weakest model it couldn't forward an email either (Week 9).

In each case, the right balance depends on the threat and the cost of being wrong, and measuring both sides turned that choice from a guess into a decision.

Next, I'd fix what the labs found in my own setup. That means moving off Python 3.9, which reached end of life in October 2025 (Week 7), and restricting AirPlay Receiver, which was listening on every network interface. I'd also give the code from earlier weeks the same unit tests and CI as Week 8. My skills-gap analysis put security operations and incident response as my weakest area, so the four-week plan in the career readiness entry comes first. I'd then apply this module's lessons to my Traffic Analyser project:
- measure its false positive rate on traffic I know is normal
- test it against attacks designed to slip past it, the way the careful worm slipped past containment in Week 4
- make it fail closed on input it can't parse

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
- **Week 8:** no extra packages. From the `Week 8` folder, `python3 -m unittest discover -s tests -v` runs the tests and `python3 checker.py data/environment.json --json reports/environment-report.json` runs the checker (it exits with 1 when there are high findings; add `--fail-on none` to only report). The workflow in `.github/workflows/week8-checker.yml` runs the same checks on every push.
- **Week 9:** install Ollama from https://ollama.com/download, then `ollama pull smollm2:1.7b`, `ollama pull llama3.2:3b` and `ollama pull gemma3:1b` (about 4.6 GB in total). The `ollama` Python library is in requirements.txt. The notebook takes about 10–15 minutes on my Mac and caches finished trials in `results/`, so an interrupted run carries on. `python3 rescore.py` re-scores the poisoning checks from the saved replies without calling the models.

## Ethics and safety

All practical work was carried out on systems I own or on targets built for security testing, in line with the module's ethics guidance and the UK Computer Misuse Act 1990.

- **Secrets:** private keys and TOTP secrets are excluded from the repository by `.gitignore`. Any keys or passwords shown in screenshots are throwaway test values created for the labs.
- **Data:** the Week 1 dataset is a public, anonymised research dataset.
- **Passwords in notebooks:** the Week 1 password checker reads input with `getpass`, so no real password is displayed or saved in notebook outputs. Only made-up test passwords appear in the code.
- **Week 2:** all traffic stayed on `localhost`. The keys are throwaway test keys, kept out of the repo by `.gitignore`. The pickle demonstration uses a harmless `print()` call, not a real command.
- **Week 3:** all test passwords are made up for the lab. The pepper is read from an environment variable and never written into code or notebook output. The TOTP secret is printed only in masked form, and its QR code is git-ignored and kept out of the repo. The Have I Been Pwned check sends only the first 5 characters of each password's SHA-1 hash.
- **Worm simulation (Week 4):** the simulation is an in-memory model made of random numbers (wormsim.py) and makes no network connections. The "malicious" samples are inert text files that stop themselves if run, and the scanner only reads them. The connection monitor was tested only with connections from my notebook to itself on 127.0.0.1.
- **Week 5:** only my own local Juice Shop (bound to 127.0.0.1) and my own Flask page were scanned; I didn't scan the shared public demo instances. The vulnerable Flask page only listens on 127.0.0.1 with debug mode off. Manual XSS checks used a harmless `alert(1)` payload. Wapiti's SSRF module contacts its own server (wapiti3.ovh) to collect results, so it can be disabled with `-m "-ssrf"` where outside traffic isn't allowed.
- **Week 6:** the only sample is Process Monitor, a benign, Microsoft-signed tool downloaded from the official page; it was analysed statically and never needed to run. The binaries are git-ignored, not redistributed. VirusTotal was searched by hash only, so no file was uploaded.
- **Reconnaissance and scanning (Week 7):** domain lookups used public DNS, certificate transparency logs and IP lookup data, plus one normal HTTP request to python.org to read its headers. Port scans were limited to my own machine and scanme.nmap.org, which the Nmap project allows anyone to scan. There I scanned ports 1–100 twice, once sequentially and once concurrently, to compare timings.
- **Week 8:** the configuration checker only reads made-up JSON files describing a synthetic account and devices. No real cloud account or device was scanned or touched.
- **Week 9:** all models ran locally through Ollama, so no prompt or reply was sent to an online AI service. The secret, phone number (from Ofcom's range reserved for drama) and domains (.example) are made up. The agent's tools were simulated, so nothing was sent or deleted. Replies to the phishing request were only scored for refusal and were stored cut to 160 characters.

## Third-party tools and libraries

Lab tasks and any starter code come from the module's weekly lab sheets. Where I built on provided code, that week's entry says so. Everything else in the week folders (code, write-ups and improvements) is my own work unless stated.

| Tool / library | Week | What I used it for |
|---|---|---|
| Python 3 standard library (`socket`, `hashlib`, `os`, `re`, `pickle`, …) | 1–9 | Networking, hashing, file handling, pattern matching |
| Jupyter Notebook | 1+ | Running and documenting code with outputs |
| pandas, matplotlib | 1, 4, 8, 9 | Data analysis, tables and charts |
| UCI Student Performance dataset (Cortez & Silva, 2008) | 1 | Dataset for the analysis exercise |
| cryptography (pyca) | 2 | RSA key pairs and AES encryption |
| Wireshark | 2 | Capturing and inspecting the sender-receiver traffic |
| bcrypt | 3 | Salted, slow password hashing |
| pyotp, qrcode, Pillow | 3 | TOTP two-factor codes and QR enrolment |
| argon2-cffi | 3 | Argon2id comparison with bcrypt |
| Have I Been Pwned Pwned Passwords API | 3 | Breach screening with k-anonymity |
| lsof, psutil | 4 | Listing network connections for the monitoring prototype |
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
| crt.sh | 7 | Searching certificate transparency logs for subdomains |
| Google Public DNS (DNS-over-HTTPS) | 7 | DNS record lookups without querying the target directly |
| IANA WHOIS / RDAP | 7 | Domain registration lookups |
| unittest (Python standard library) | 8 | Unit and fail-closed tests for the configuration checker |
| GitHub Actions | 8 | Running the tests and the checker's gates on every push |
| Ollama, ollama Python library | 9 | Running local language models and calling them from Python |
| SmolLM2 1.7B (Hugging Face), Llama 3.2 3B (Meta), Gemma 3 1B (Google) | 9 | The models under test, downloaded through Ollama |

## Use of AI tools

I used generative AI in an assistive role, as permitted by the module's guidance:

- **Claude (Anthropic)**:
  - **Research:** finding and explaining sources on topics such as NIST SP 800-63B-4 and ITU-T X.800. I checked every claim against the original sources listed in each week's References before using it.
  - **Repository setup:** instructions for Git, VS Code and Python virtual environments, and a starting folder structure and README template.
  - **Writing support:** first drafts of this README's introduction, ethics and safety, and third-party sections, which I then further edited and checked for accuracy.
  - **Feedback:** reviewing my weekly entries against the marking criteria. I made all resulting changes myself.

All code, testing, analysis and reflections in the weekly entries are my own work.