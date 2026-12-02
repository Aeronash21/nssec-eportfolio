# Career Readiness

I'm building Traffic Analyser for my Final Project in Computer Science. It is a web app that uses machine learning, trained on the UNSW-NB15 dataset, to help cybersecurity students and trainee analysts spot malicious network traffic in uploaded CSV files. I picked three London entry-level roles that each match a different part of that project:
- the analyst who investigates suspicious traffic
- the engineer who builds the platform that detects it
- the machine learning engineer who puts models into a security product

## Three roles I researched

### How I chose the adverts
- I started on job aggregators (Built In London, IT Jobs Watch, Totaljobs), searching London for "graduate SOC analyst", "junior detection engineer" and "security data scientist".
- Problem: most results were stale. The pages said "posted 10 days ago" with no real date, and when I opened them several had already been taken down. Thought Machine's Junior Threat Detection and Response Engineer and Our Future Health's entry-level Detection Engineer were both removed in June 2026. Junior security data science roles hardly exist: the London "cyber data scientist" adverts I found asked for five or more years' experience.
- How I diagnosed it: I opened each advert on the employer's own careers page and checked for a removal notice and an actual date.
- What I changed: I switched to graduate-scheme trackers (The Inroad, Gradcracker) and employers' careers pages, which give opening dates and recruitment windows. I also widened the third role from "security data scientist" to "AI engineer at a security company".
- Alternative I considered: Darktrace is the company closest to Traffic Analyser, since its self-learning AI looks for threats in network traffic. But its entry-level Cyber Analyst roles were in Cambridge, and one required fluency in French, German, Italian or Arabic. I left it out of the three and kept it as a later target (see the development plan).

### The three adverts
| | Role 1 (first choice) | Role 2 | Role 3 |
|---|---|---|---|
| Job title | Cybersecurity Analyst (Full-Time: New Grad) | Graduate Programme 2027: Information Security Engineer (Operations) | Graduate AI Engineer |
| Company | Jane Street | Revolut | ThreatAware |
| Location | London (City office) | London office, about 3 days a week on site (the programme also runs in other hubs) | London |
| Source | [Jane Street careers site](https://www.janestreet.com/join-jane-street/position/8072596002) | [Revolut careers site](https://www.revolut.com/careers/position/graduate-programme-2027-information-security-engineer-operations-ad6376ba-a04d-4540-a63d-1cdb90542221/) | [TARGETjobs](https://targetjobs.co.uk/jobs/graduate-ai-engineer-220516) and [WeAreDevelopers](https://www.wearedevelopers.com/en/jobs/ext/5728609/graduate-ai-engineer) |
| Date | Opened 14 August 2026 (The Inroad tracker), still open on 2 December 2026, rolling | Applications opened June 2026 and the advert was last updated 10 September 2026; recruitment runs July to December 2026, so it closes this month | Posted around 30 November 2026 (shown as "2 days ago" when I checked on 2 December 2026) |

### Role 1 – Cybersecurity Analyst, Jane Street (first choice)
- What the job involves:
  - protecting the firm's people, data and infrastructure
  - building the team's own tools (a SOAR platform, email content scanning, the alerting stack)
  - researching threats, hunting for them in company data and writing detection code
  - tuning detections for quality over volume, and owning the whole detection and response lifecycle, including incident response and remediation
  - threat modelling and explaining security trade-offs to colleagues
- Required:
  - a computer science, engineering or information systems degree (or one in progress)
  - strong programming skills
  - managing code and configuration in version control
  - familiarity with threat modelling
  - a keen interest in cybersecurity news
  - being able to explain your own security decisions
  - staying composed under pressure, with humility and curiosity
- Why it appeals: it's the job Traffic Analyser imitates, done properly. The analysts write code rather than only watching dashboards, and "quality over volume" is the precision versus alert-fatigue trade-off I already face when picking my model's threshold.

### Role 2 – Graduate Information Security Engineer (Operations), Revolut
- What the job involves:
  - developing new capabilities for the security monitoring and response platform
  - monitoring and analysing alerts
  - responding to incidents with engineering teams
  - automating monitoring, analysis and response
  - supporting threat hunting and designing data-driven ways to detect risk
- Required:
  - a predicted or achieved 2:1 in a STEM bachelor's or master's degree, graduating in 2025, 2026 or 2027
  - a portfolio of coding projects
  - problem solving and a proactive, results-driven attitude
  - good communication
  - confidence in a fast-paced team
- The programme lasts 12 months, starting in early or late 2027. Top performers may be offered a permanent role.
- Why it appeals: "data-driven solutions for risk detection" describes Traffic Analyser exactly, and it's the only one of the three adverts that asks for a coding portfolio, which I already have.

### Role 3 – Graduate AI Engineer, ThreatAware
- What the job involves:
  - taking AI features from proof of concept to production
  - designing prompts and building evaluation frameworks
  - working on retrieval pipelines and grounding the model's outputs in real data
  - adding safety checks and guardrails for enterprise security customers
- Required:
  - a computer science, ML or data science degree, or equivalent hands-on experience
  - strong ML foundations
  - some work with large language models (coursework, internships or personal projects)
  - clean, tested Python
- Nice to have: evaluation frameworks, retrieval-augmented generation (RAG), conversational AI, and any exposure to cybersecurity or security operations.
- Why it appeals: it matches the machine learning side of Traffic Analyser, and the security background most applicants list as a bonus is the part of my profile I'm most confident about.

## Company research

### Jane Street
- What they do: a global trading firm and liquidity provider, founded in 2000, with more than 2,600 employees in five offices, trading on more than 200 venues in 45 countries. It made a record $39.6 billion of trading revenue in 2025.
- Recent news: Reuters reported a loss of about $15 billion in July 2026, its first losing month in about a decade, after which it reduced its risk. It is still fighting a market manipulation case brought by India's regulator, SEBI, and a 2026 lawsuit over the 2022 Terra collapse. It's also building its own data centres for AI computing.
- Likely security challenges:
  - Confidentiality: its trading strategies and code are its crown jewels, and it has no retail customers. Insider threats and theft of intellectual property matter more here than leaks of customer data.
  - Integrity and availability: a trading system that receives tampered market data, or goes down for even a few minutes, loses money directly. This is closer to the Dyn and Colonial Pipeline case studies from the workshop than to Equifax.
  - People: well-paid staff are attractive phishing targets, which is why the analysts build their own email content scanning.
  - New attack surface: new data centres and large cloud computing contracts add suppliers and infrastructure to defend.
  - Regulators' investigations rely on trustworthy trade records, which are X.800's integrity and non-repudiation services in practice.
- Fit:
  - Mission: providing market liquidity isn't a cause I feel strongly about, but the engineering culture is where I'd learn fastest.
  - Work environment and growth: the advert expects analysts to mentor newer analysts.
  - Location: the role is office-based in the City, which I can reach from Goldsmiths.
- Summary: a strong technical fit and the best match for how I like to work, building detection tools in code. It's a weaker match on mission, and the July loss and legal cases show the business can be volatile.

### Revolut
- What they do: a global financial app and bank with more than 80 million customers and over 13,000 staff. In March 2026 the PRA lifted the restrictions on its UK banking licence and Revolut Bank UK launched to its 13 million UK customers. It reported a record profit of $2.3 billion on $6 billion of revenue for 2025.
- Past incident: in September 2022 an attacker used social engineering on an employee to reach a Revolut database, exposing the personal details of 50,150 customers. No passwords or card PINs were taken, but phishing campaigns aimed at customers followed.
- Likely security challenges:
  - Confidentiality: personal and financial data for tens of millions of people, the same kind of data lost in the Equifax case study.
  - Integrity: account takeover and scams that push customers into authorising payments to fraudsters, at a huge scale.
  - Availability: as a newly licensed UK bank it has to meet regulators' operational resilience expectations, so app outages are a regulatory problem as well as a customer one.
  - People: the 2022 incident shows staff are a way in, so detection can't rely on technical controls alone.
  - Volume: with that many customers, alerts can't all be checked by hand, which is why the role stresses automation and data-driven detection.
- Fit:
  - Mission: giving people more visibility and control over their money matters to me.
  - Work environment: the advert asks for a proactive, results-driven mindset in a fast-paced team, a trade-off between learning quickly and working under pressure.
  - Growth: a structured 12-month programme, but a permanent job isn't guaranteed.
  - Location: London, about 3 days a week in the office.
- Summary: a good fit for the detection engineering path, and the closest to Traffic Analyser's purpose of finding risky activity in large datasets. The recruitment window closes in December 2026, so this is the one I need to act on now.

### ThreatAware
- What they do: a London start-up founded in 2019 by Jon Abbott. It makes a cyber asset management and cyber hygiene platform that connects to an organisation's existing security tools through more than 150 integrations, finds every device, and checks that each one's security controls are working. It grew to over 100 client organisations and became profitable without outside investment. In February 2026 it raised $25 million from One Peak to expand into North America and launch an AI-powered security workspace. It has around 30 staff.
- Likely security challenges:
  - Supply chain: ThreatAware holds API access to the security tools of more than 100 organisations. A breach of ThreatAware would be a supply-chain incident like SolarWinds or MOVEit from the workshop. Least privilege matters a lot here (read-only API keys, separate secrets for each customer, strict isolation between customers' data).
  - LLM risks: customer data such as device names or log fields could carry text aimed at the model (prompt injection, LLM01 in the OWASP Top 10 for LLM Applications), or the model could reveal one customer's data to another (sensitive information disclosure, LLM02). That's why the advert mentions safety checks and guardrails.
  - Integrity: customers decide what to fix based on ThreatAware's data. A device it misses is a security failure, in the same way a false negative is in Traffic Analyser.
- Fit:
  - Work environment: a small team, where I'd ship real features and own more of the product.
  - Trade-offs: less structure and more risk than a large employer, although being profitable and newly funded lowers that risk.
  - Location: London.
- Summary: the best match for the machine learning side of my profile. Working with LLMs is a hard requirement that I don't meet yet, so this is a stretch target for early 2027, after the development plan below.

## Skills-gap table
None of the three adverts asks for a certification, and I don't hold any yet. The certifications I did see were on other London adverts. Our Future Health's Detection Engineer advert listed Security+, SC-200 and AZ-500 as helpful but not essential, and a Tier 1 SOC advert asked for hands-on Microsoft Sentinel and Defender experience. The table therefore focuses on skills.

Asked for by: JS = Jane Street, RV = Revolut, TA = ThreatAware.

| Skill or certification asked for | Asked for by | My evidence | Gap (none / partial / missing) | Action and target date |
|---|---|---|---|---|
| Strong programming; clean, tested Python | JS, RV, TA | [Week 2](../Week%202/) improved sender and receiver; [Week 5](../Week%205/) Wapiti report parser; [Week 6](../Week%206/) triage pipeline; Traffic Analyser | Partial: plenty of Python, but almost no automated tests | Add a pytest suite (15+ tests) to Traffic Analyser – 27 Dec 2026 |
| Code and configuration in version control | JS | This repository's commit history | Partial: I work alone and commit straight to main, with no branches, reviews or CI | Move Traffic Analyser to branches, pull requests and GitHub Actions CI – 27 Dec 2026 |
| A portfolio of coding projects | RV | This ePortfolio; Traffic Analyser | Partial: Traffic Analyser isn't entirely finished yet | Publish the repository with a README and results, and link it here – 3 Jan 2027 |
| Threat modelling; explaining security trade-offs | JS | [Week 2](../Week%202/) CIA and X.800 critique; [Week 3](../Week%203/) what an attacker can do with the database; [Week 5](../Week%205/) pen-test report | Partial: done informally, never with a method like STRIDE | STRIDE threat model of Traffic Analyser's CSV upload and model – 27 Dec 2026 |
| Writing detection logic / detection code | JS, RV | [Week 6](../Week%206/) YARA rules tested for true and false positives; Traffic Analyser's classifier | Partial: file signatures and an ML model, but no rules that run on logs | Write 3 Sigma rules and test them on the BOTS v3 dataset – 20 Dec 2026 |
| Triaging alerts and tuning for quality over volume | JS, RV | [Week 5](../Week%205/) checking a scanner finding for false positives; [Week 6](../Week%206/) triage report | Partial | Per-class precision and recall for Traffic Analyser, and a justified alert threshold – 3 Jan 2027 |
| Incident response and remediation | JS, RV | None yet: Week 6 was static triage, not a live incident | Missing | Two written incident reports from malware-traffic-analysis.net exercises – 13 Dec 2026 |
| Threat hunting in logs and network data | JS, RV | [Week 2](../Week%202/) Wireshark captures; Traffic Analyser (UNSW-NB15 flow records) | Partial: a labelled 2015 dataset, not live, unlabelled telemetry | Answer 10 BOTS v3 questions in Splunk – 20 Dec 2026 |
| SIEM, SOAR and automating monitoring and response | JS, RV | [Week 6](../Week%206/) batch triage with JSON output; [Week 5](../Week%205/) automated report analysis | Missing for SIEM and SOAR; partial for automation | Splunk with BOTS v3 (above); add webhook alerts to Traffic Analyser – 31 Jan 2027 |
| Strong ML foundations | TA | Traffic Analyser; [Week 1](../Week%201/) pandas data analysis | Partial: the model works, but there's no written evaluation in my portfolio | Model card with a confusion matrix and per-class metrics – 3 Jan 2027 |
| Working with LLMs (prompts, evaluation, RAG) | TA | None | Missing | LLM explanation of flagged rows in Traffic Analyser, scored on 20 hand-checked cases – 3 Jan 2027 |
| AI safety checks and guardrails | TA | [Week 5](../Week%205/) injection and output encoding; [Week 2](../Week%202/) tamper testing | Partial: web injection yes, prompt injection no | Five prompt-injection tests hidden in uploaded CSV fields, against OWASP LLM01 – 3 Jan 2027 |
| Exposure to cybersecurity or security operations | TA | Weeks [2](../Week%202/), [3](../Week%203/), [5](../Week%205/), [6](../Week%206/) | None | Keep adding weeks to this portfolio |
| Keen interest in cybersecurity news | JS | Reading for each week's write-up | Partial: not yet a habit | Read the NCSC weekly threat report every Friday and log one item a week in this folder – from 4 Dec 2026 |
| STEM degree, predicted 2:1, graduating 2025–2027 | RV, JS | Goldsmiths degree in progress | Partial: the 2:1 depends on my final marks, and Revolut needs me to graduate by 2027 | Keep my module average at 2:1 level; if I graduate after 2027, apply for Revolut's Internship Programme 2027 for the same team instead – by 11 Dec 2026 |
| Communication and composure under pressure | JS, RV | [Week 5](../Week%205/) pen-test report and [Week 6](../Week%206/) triage report written for a reader | Partial: written, not spoken | Present Traffic Analyser to my seminar group or a student society – 28 Feb 2027 |

## Four-week development plan
Every resource is free. The targets are things I can show in this repository.

| Week | Dates | Focus | Free resources | Measurable target | Gaps it closes |
|---|---|---|---|---|---|
| 1 | 7–13 Dec 2026 | Investigating real malicious traffic | malware-traffic-analysis.net traffic analysis exercises (PCAPs with answers); Wireshark | Two incident reports, each naming the infected host, the IOCs and at least 3 MITRE ATT&CK techniques. Submit the Revolut application by 11 December | Incident response, threat hunting |
| 2 | 14–20 Dec 2026 | SIEM and detection as code | Splunk Enterprise free trial with the Boss of the SOC v3 dataset; SigmaHQ rules; MITRE ATT&CK | Answer 10 BOTS questions; write 3 Sigma rules and show each one firing on BOTS data, noting false positives | SIEM, detection code |
| 3 | 21–27 Dec 2026 (lighter, Christmas) | Engineering hygiene and a threat model | pytest; GitHub Actions (free for public repositories); OWASP Threat Modeling Cheat Sheet | 15+ tests and CI passing on every push; a STRIDE table with at least 6 threats and mitigations for the CSV upload | Tested code, version control, threat modelling |
| 4 | 28 Dec 2026 – 3 Jan 2027 | ML evaluation and a first LLM feature | scikit-learn documentation; Google's Machine Learning Crash Course; OWASP Top 10 for LLM Applications | A model card with per-class precision and recall; an LLM explanation feature scored on 20 hand-checked cases; 5 prompt-injection tests logged | ML foundations, LLMs, guardrails |

After the four weeks I'll apply to Jane Street (rolling) in January with the new evidence, apply to ThreatAware once the LLM feature works, and watch for Darktrace's next early careers round. The malware-traffic-analysis.net archives contain live malware, so I'll analyse the PCAPs on my Mac and never extract or run the binaries, the same rule I followed in Week 6.

## Mapping to UK Cyber Security Council specialisms and CyBOK
The core knowledge areas below come from SFIA's mapping of the Council's Cyber Career Framework to CyBOK.

| Role | Closest UKCSC specialism | Core CyBOK knowledge areas | What my portfolio already covers |
|---|---|---|---|
| Jane Street analyst | Network Monitoring and Intrusion Detection; Incident Response | Network Security; Security Operations & Incident Management | Network traffic in [Week 2](../Week%202/); intrusion detection in Traffic Analyser; malware triage in [Week 6](../Week%206/) |
| Revolut operations engineer | Secure Operations | Security Operations & Incident Management; Authentication, Authorisation & Accountability | Authentication and 2FA in [Week 3](../Week%203/); automated triage in [Week 6](../Week%206/) |
| ThreatAware AI engineer | Secure System Development | Secure Software Lifecycle; Software Security | Fixing and rescanning my own vulnerable page in [Week 5](../Week%205/); replacing pickle with JSON in [Week 2](../Week%202/) |

What the mapping shows: Security Operations & Incident Management is core to two of my three roles, and a survey of the framework found it is the knowledge area most often core to UKCSC specialisms (six of them). It's also the area my portfolio covers least, with no SIEM work and no incident response. That's why weeks 1 and 2 of the plan focus on it. I'll read the CyBOK SOIM knowledge area alongside them, because its sections on misuse and anomaly detection are the theory behind Traffic Analyser.

## Joint reflection (~150 words)
Comparing the three adverts showed me that security jobs and machine learning jobs are converging. Jane Street wants analysts who write detection code, Revolut wants data-driven risk detection, and ThreatAware wants ML engineers who understand security data. Traffic Analyser sits where all three meet. For my first choice, the Jane Street analyst role, the gap that matters most is investigating real, unlabelled telemetry: my model classifies pre-labelled lab traffic from 2015, while an analyst has to explain every alert and keep false positives down. Free PCAP and Boss of the SOC investigations can close that gap outside university, and a university project could test Traffic Analyser on traffic I capture myself. An evaluated LLM feature closes the ThreatAware gap, and pull requests with CI close the testing gap.

## Limitations and trade-offs
- Adverts are snapshots: two of the adverts I first picked disappeared during the search, and the dates on aggregator sites were relative or missing. The three adverts above were checked on the employers' own pages or with a dated listing on 2 December 2026.
- I didn't use Glassdoor reviews, because the site needs an account and reviews come from a self-selected group of people. I judged culture from the adverts' own wording and from news coverage instead.
- The sample is small and London-centred, and two of the three roles are in finance. That reflects London's entry-level security market, but it isn't the whole UK picture.
- Specialist versus generalist: aiming at the ML and detection niche makes me stand out for roles like ThreatAware's or Darktrace's. The much more common Tier 1 SOC roles ask for Microsoft Sentinel and Defender experience I don't have, so the plan keeps a SIEM week to stop me over-specialising.
- What an attacker could still do: UNSW-NB15 was generated in a lab in 2015. A model trained on it can be evaded by traffic that doesn't look like the old attacks, or by an attacker who shapes their traffic to fall below the threshold (adversarial evasion). An employer is likely to ask about that, and it's why the evaluation work in week 4 matters more than a high accuracy score.

## References
- Jane Street (2026) Cybersecurity Analyst, London. Available at: https://www.janestreet.com/join-jane-street/position/8072596002 (Accessed: 2 December 2026)
- Revolut (2026) Graduate Programme 2027: Information Security Engineer (Operations). Available at: https://www.revolut.com/careers/position/graduate-programme-2027-information-security-engineer-operations-ad6376ba-a04d-4540-a63d-1cdb90542221/ (Accessed: 2 December 2026)
- ThreatAware (2026) Graduate AI Engineer. TARGETjobs. Available at: https://targetjobs.co.uk/jobs/graduate-ai-engineer-220516 (Accessed: 2 December 2026)
- The Inroad (2026) Cybersecurity graduate schemes in the UK. Available at: https://www.the-inroad.com/graduate-schemes/cybersecurity/uk (Accessed: 2 December 2026)
- Bloomberg Government (2026) Jane Street snatches Wall Street crown with record-breaking haul, 24 April. Available at: https://news.bgov.com/new-york-brief/jane-street-snatches-wall-street-crown-with-record-breaking-haul
- Reuters via Investing.com (2026) Jane Street took $15 billion hit in July, 14 August. Available at: https://www.investing.com/news/stock-market-news/exclusivejane-street-took-15-billion-hit-in-july-tied-to-situational-awareness-sources-say-4861577
- Revolut (2026) Revolut launches UK bank, 11 March. Available at: https://www.revolut.com/en-GB/news/revolut_launches_uk_bank/
- TechCrunch (2022) Revolut confirms cyberattack exposed personal data of tens of thousands of users, 20 September. Available at: https://techcrunch.com/2022/09/20/revolut-cyberattack-thousands-exposed
- Business Wire (2026) ThreatAware secures $25M from One Peak, 26 February. Available at: https://www.businesswire.com/news/home/20260226046920/en
- Darktrace (n.d.) Early careers program. Available at: https://www.darktrace.com/early-careers-pathway
- SFIA Foundation (n.d.) UKCSC specialisms mapped to SFIA and CyBOK. Available at: https://sfia-online.org/en/tools-and-resources/standard-industry-skills-profiles/ukcsc-and-cybok/ukcsc-specialisms-mapped-sfia-cybok
- CyBOK (2021) Security Operations & Incident Management Knowledge Area, version 1.0.2. Available at: https://www.cybok.org/media/downloads/Security_Operations_Incident_Management_v1.0.2.pdf
- University of Warwick (n.d.) Classifications and diversity of expertise. Available at: https://warwickcim.github.io/cyberexpertisediversity_survey/content/diversity.html
- OWASP (n.d.) OWASP Top 10 for LLM Applications. Available at: https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/
- Duncan, B. (n.d.) Malware-Traffic-Analysis.net traffic analysis exercises. Available at: https://malware-traffic-analysis.net/training-exercises.html
- Splunk (n.d.) Boss of the SOC dataset version 3. Available at: https://github.com/splunk/botsv3

## AI use
Claude (Anthropic) helped me search for adverts and company information. I checked every advert and source link myself.