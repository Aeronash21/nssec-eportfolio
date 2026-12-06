# Week 8 – IoT and Cloud Security

## 1. Aim
The lecture's main point is that most cloud incidents aren't clever attacks but misconfigurations: public storage buckets, firewall rules open to the world, logging switched off, data left unencrypted. With IoT, the equivalent problems are default passwords, telnet and devices that never get updated. Who is supposed to fix each problem depends on the shared responsibility model. The seminar this week went through the assessment and its marking criteria, so this entry also records what I changed in response to feedback: the criteria themselves, and AI reviews of my drafts against them (declared in the main README's Use of AI tools section).

I built a small configuration checker that reads a JSON description of a cloud account and its IoT devices and reports misconfigurations from the lecture. The checks themselves are data, kept in a separate rules file, and every finding records who is responsible for fixing it. Beyond the brief:
- every finding has a stable rule ID (CLD-001, IOT-002…) and the report is JSON
- unit tests for three rules, and a set of "fail closed" tests: input the checker can't check has to become a finding, never a silent pass
- a GitHub Actions workflow runs the tests and the checker on every push
- a scale test on 6,000 generated resources, checking that the counts it reports exactly match what was injected

All the data is synthetic and made up for this lab: no real cloud account or device was touched.

The evidence for every task is the saved output in week8exercises.ipynb, run on 6 December 2026, which shows each result next to the code that produced it. The JSON report it wrote is in reports/environment-report.json. The tables in this README are copied from those outputs. I haven't used screenshots.

## 2. Key concepts
- Why IoT devices are weak (lecture): they are cheap, have little memory or processing power, often ship with default passwords and unnecessary services switched on, and are rarely updated. Mirai (2016) took over devices simply by logging in with factory passwords and used them for huge DDoS attacks. Unencrypted protocols such as telnet and plain MQTT let anyone on the network read or change the traffic, and devices on the same network as everything else give an attacker a way to move sideways. The OWASP IoT Top 10 lists these as I1 (weak or default passwords), I2 (insecure network services), I4 (no secure update mechanism), I5 (outdated components) and I7 (insecure data transfer). Since 29 April 2024, UK law has banned universal default passwords on consumer connectable products.
- Cloud service models and shared responsibility (lecture): the provider is responsible for security of the cloud (data centres, hardware, the hypervisor, the storage service itself), and the customer is responsible for security in the cloud (their data, accounts, configuration, and anything they run). How much is the customer's depends on the model: most with IaaS, least with SaaS. The lecture says misunderstanding this split is a primary cause of incidents.

  An example from my tool: analytics-db failed CLD-010, "Database storage is not encrypted". The provider has done its part, since the database service supports encryption at rest and runs the key infrastructure. But someone in the customer's account created the database with encryption switched off, so the finding is the customer's to fix, and no amount of security on the provider's side helps. Compare IOT-003 on the lobby camera, "Firmware updates are not signed": only the manufacturer can fix that. The customer can only isolate the camera or replace it. My rules file records an owner for every rule, so the report says who has to act, not just what is wrong.
- Misconfiguration is the main risk (lecture): over 60% of cloud incidents, according to the studies the lecture cites. The Capital One case study combined a misconfigured web application firewall with an IAM role that had too many permissions. The lecture's fix is automated configuration scanning against hardening guides such as the CIS Benchmarks, which is what my toy tool does on a small scale.
- Why treating rules as data matters for maintaining a scanner: the engine (checker.py) only knows how to read a rule and evaluate a few operators, such as equals, greaterThan, contains and openToWorld. Every check is a record in rules.json with an ID, severity, resource type, conditions, owner, reference and fix. That means:
  - adding or changing a check is a small, reviewable data change, and the tested engine doesn't change (Task 4 shows the code's hash staying the same)
  - someone who doesn't write Python, such as an auditor, can read and review the rules
  - rules carry their own IDs and version, so a report says exactly which rule set produced it, and findings can be tracked from one run to the next
  - the same rules could be pointed at a different input format later without being rewritten

  The cost is that a typo in a rule is now a data error, not a code error, so the engine has to validate rules and report broken ones (CHK-002) instead of silently skipping them.
- Fail closed vs fail open: a security check that can't decide should fail closed, treating "couldn't check" as a problem. Saltzer and Schroeder called this fail-safe defaults: base decisions on explicit permission, not on the absence of a reason to refuse. A scanner that skips a resource with a missing field reports the same thing as a scanner that checked it and found it fine, which is the worst possible failure for a security tool.
- Stable rule IDs and a CI gate: if a finding keeps the same ID from run to run, it can be tracked, ticketed, suppressed with a reason, or used to fail a build. Running the checker in continuous integration turns "please remember to scan" into a gate that every change has to pass.

## 3. What I did
### Task 1 – Synthetic dataset and the rules
- data/environment.json describes a made-up account: four storage buckets, five security groups, four users, two databases, the account's audit-log setting and four IoT devices. I configured some of each badly on purpose and some correctly, so the report has to show both. data/secureEnvironment.json is the same account after the fixes.
- rules.json holds 18 rules, 12 for the cloud and 6 for IoT, each linked to the lecture or the OWASP IoT Top 10:

| ID | check | severity | owner |
|---|---|---|---|
| CLD-001 | storage bucket is publicly accessible (unless marked public by design) | high | customer |
| CLD-002 | storage bucket not encrypted at rest | medium | shared |
| CLD-003 | bucket access logging disabled | low | customer |
| CLD-004 | SSH or RDP open to the whole internet (IPv4 or IPv6) | high | customer |
| CLD-005 | all ports open to the whole internet | critical | customer |
| CLD-006 | human user without multi-factor authentication | high | customer |
| CLD-007 | access key older than 90 days | medium | customer |
| CLD-008 | account with full administrator rights | high | customer |
| CLD-009 | database reachable from the internet | critical | customer |
| CLD-010 | database storage not encrypted | high | shared |
| CLD-011 | database backups switched off | medium | shared |
| CLD-012 | audit logging disabled | high | customer |
| IOT-001 | device still uses default credentials | critical | customer (manufacturer should force a change) |
| IOT-002 | telnet (port 23) enabled | high | customer |
| IOT-003 | firmware updates not signed | high | manufacturer |
| IOT-004 | firmware more than a year old | medium | customer and manufacturer |
| IOT-005 | device sends data without TLS | high | shared (manufacturer and customer) |
| IOT-006 | device on the corporate network, not the IoT VLAN | medium | customer |

- Code: rules.json, checker.py; week8exercises.ipynb, first cell

### Task 2 – Running the checker
- checker.py loads the rules, checks every resource against every rule for its type, and writes a JSON report with a summary and a finding per problem (rule ID, severity, resource, the values that matched, owner, reference and fix). On the command line, it exits with 1 if any finding is at or above a chosen severity, so CI can use it.
- Code: checker.py (checkFile, checkEnvironment, buildReport, main); week8exercises.ipynb, task 1
- What the result shows: 27 findings (4 critical, 12 high, 9 medium, 2 low), and 7 of the 20 resources were clean:

| resource | findings |
|---|---|
| lobby-camera | IOT-001, IOT-002, IOT-003, IOT-004, IOT-005, IOT-006 (every IoT rule) |
| acme-customer-exports | CLD-001, CLD-002, CLD-003 |
| analytics-db | CLD-009, CLD-010, CLD-011 |
| legacy-sg | CLD-004, CLD-005 |
| bob | CLD-006, CLD-007 |
| acme-dev-scratch | CLD-002, CLD-003 |
| smart-plug-kitchen | IOT-004, IOT-005 |
| badge-reader-door2 | IOT-001, IOT-006 |
| admin-sg, windows-jump-sg | CLD-004 |
| alice | CLD-008 |
| ci-deploy | CLD-007 |
| account-trail | CLD-012 |
| acme-website-assets, acme-backups, web-sg, vpn-admin-sg, carol, orders-db, thermostat-3f | clean |

  The clean resources matter as much as the findings, because they show the rules don't fire on good configurations:
  - acme-website-assets is public, but it's marked public by design (it hosts website files), so CLD-001 leaves it alone.
  - vpn-admin-sg allows SSH, but only from 10.8.0.0/16, so CLD-004 doesn't fire. windows-jump-sg allows RDP from ::/0, every IPv6 address, and is caught. A check that only looked for 0.0.0.0/0 would have missed it.
  - ci-deploy has no MFA, but it's a service account, so CLD-006 (which only applies to human users) doesn't fire. Its 120-day-old key is still caught by CLD-007.

  legacy-sg, which allows every port from anywhere, triggers both CLD-004 and CLD-005. Both are true, but a real tool would group them so one bad rule doesn't count twice.

### Task 3 – Shared responsibility in the report
- Each finding carries its rule's owner, so the notebook can group the report by who has to act.
- Code: week8exercises.ipynb, shared responsibility section
- What the result shows:

| owner | findings | rules |
|---|---|---|
| customer | 20 | CLD-001, 003, 004, 005, 006, 007, 008, 009, 012, IOT-001, 002, 004, 006 |
| shared | 6 | CLD-002, CLD-010, CLD-011, IOT-005 |
| manufacturer | 1 | IOT-003 |

  20 of the 27 findings are entirely the customer's, which matches the lecture's point: the provider can only offer the controls, and the customer has to switch them on. The shared ones are the clearest examples of the model. For storage encryption (CLD-002 and CLD-010), the provider supplies the encryption and keys, and the customer has to turn it on. For backups (CLD-011), the provider runs the backup system, and the customer chooses how long backups are kept, which for analytics-db was zero days.

### Task 4 – Rules as data
- To test the design, I added a new rule to a copy of rules.json without touching checker.py: IOT-007, "Unencrypted MQTT port 1883 is open". I also tried three deliberately broken rules.
- Code: week8exercises.ipynb, task 2; reports/rulesWithIot007.json
- What the result shows:
  - Findings went from 27 to 28, and the new one was smart-plug-kitchen (openPorts=[1883]). The SHA-256 hash of checker.py was the same before and after, so the engine really didn't change.
  - The broken rules were all reported, not skipped:

| broken rule | what the checker reported |
|---|---|
| IOT-008 uses an operator that doesn't exist (regex) | CHK-002: unknown operator 'regex' |
| IOT-009 misspells a field (defaultCredential) | CHK-001 on all four devices: field 'defaultCredential' is missing |
| a rule with the ID iot10 | CHK-002: id must look like ABC-123 so findings stay trackable |

  The misspelled field is the important one. Treated as "no match", it would have quietly turned off the default-password check for every device. Treated as "can't check", it produces four loud findings.

### Task 5 – Fail closed
- data/malformed holds nine files, each broken in a different way, plus a check on a file that doesn't exist. Every one has to produce at least one finding and exit code 1. To show why this matters, I compared my checker with a naive one written the obvious way: get() with defaults, plain comparisons, and errors caught and ignored.
- Code: checker.py (CannotEvaluate, sameType, getField, engineFinding); week8exercises.ipynb, task 3
- What the result shows:

| file | what's wrong | my checker | naive checker |
|---|---|---|---|
| badCidr.json | 0.0.0.0/33 is not a valid address range | 2 findings (CHK-001, one per rule) | 0 |
| emptyFile.json | empty file | CHK-000: could not parse | 0 |
| missingField.json | a user has no mfaEnabled field | CHK-001: field 'mfaEnabled' is missing | 0 |
| missingSection.json | the iotDevices section is gone | CHK-000: required section missing, its rules could not run | 0 |
| notJson.json | file cut off halfway | CHK-000: could not parse | 0 |
| sectionWrongShape.json | securityGroups is a string | CHK-000: should be a list or object | 0 |
| stringBoolean.json | publicAccess is "yes", not true | CHK-001: expected bool, got 'yes' | 0 |
| textNumber.json | firmwareAgeDays is "unknown" | CHK-001: expected a number, got 'unknown' | 0 |
| topLevelList.json | the file is a list, not an object | CHK-000: top level must be an object | 0 |
| doesNotExist.json | no such file | CHK-000: no such file | 0 |

  My checker: 0 of 10 passed silently, and every one exited with code 1. The naive checker: all 10 passed silently. To be fair to it, it isn't simply broken: on the good dataset it found the open admin ports, default passwords, old firmware, public bucket and missing MFA, and on the fixed dataset it correctly found nothing. It just can't tell "fine" from "couldn't tell". stringBoolean.json shows why that matters: "yes" == True is false in Python, so a public bucket written slightly wrong looks private.

  Fail closed mustn't mean "always fail", so the fixed dataset has to come back clean, and it did: 0 findings, exit code 0.

### Task 6 – Unit tests and the CI gate
- tests/testChecker.py uses Python's built-in unittest, so CI needs no extra packages. It has 16 tests:
  - three rules, each tested both ways: CLD-001 public bucket (public, private and public by design), CLD-004 open admin port (SSH from anywhere, RDP from any IPv6 address, SSH from the VPN range, HTTPS from anywhere), IOT-001 default credentials
  - stable IDs: the rule file is valid, IDs are unique and match ABC-123, and the same input gives a byte-identical report
  - fail closed: every malformed file gives a CHK finding and exit code 1, a missing file gives CHK-000, a broken rule gives CHK-002, and the fixed dataset gives no findings at all
- The workflow, .github/workflows/week8-checker.yml at the top of the repository, runs on every push and pull request, on Python 3.9 (what my Mac uses) and 3.12. It runs the unit tests, then three gates:
  1. the fixed dataset must have no findings at all
  2. the vulnerable dataset must be blocked
  3. every malformed file must be blocked

  Finally, it writes the report into the job summary. Gate 2 checks both the exit code and that the JSON report was written with high findings, because a crash also exits with 1 (see section 4). The notebook's task 4b runs this step against a deliberately broken checker. The workflow's result shows in the repository's Actions tab.
- Code: tests/testChecker.py; .github/workflows/week8-checker.yml; week8exercises.ipynb, task 4
- What the result shows: "Ran 16 tests in 0.003s, OK". Running the gate commands from the notebook gave the exit codes CI relies on:

| command | exit code |
|---|---|
| checker.py data/secureEnvironment.json --fail-on info | 0 (no findings at all) |
| checker.py data/environment.json (default: fail on high) | 1 |
| checker.py data/environment.json --fail-on critical | 1 (it has 4 criticals) |
| checker.py data/environment.json --fail-on none | 0 (report only) |
| checker.py data/malformed/stringBoolean.json | 1 |

### Task 7 – Acting on feedback
The feedback came from two places, and the table says which:
- Seminar: the marking criteria we went through, which put the top bands on trade-offs and limitations (21–24), debugging and alternative solutions (24–27) and original improvements (27–30).
- AI review: reviews of my draft entries against those criteria by Claude, as declared in the main README's Use of AI tools section.

The AI reviews were mostly about accuracy and evidence. The Week 4 and Week 7 rows are from AI reviews, not the seminar: I pushed those weeks on 4 December, after the seminar.

| source | feedback | what I changed |
|---|---|---|
| Seminar | The top bands reward trade-offs, limitations, debugging and alternative solutions | Gave these more space in my later entries: testing my own tools against their failure cases (Week 4's false positives on my own files, Week 7's accuracy check against netstat, this week's broken inputs), and listing limitations and what an attacker could still do |
| AI review | Placeholders left in the write-ups (Week 2's problems section, Week 5 Task 5) | Deleted them rather than filling them in. Week 2's was a prompt to add more problems. Week 5's were for two Juice Shop checks I hadn't done, and Task 5 now says plainly that they weren't done. I now search every README for leftover template text before pushing |
| AI review | A Week 6 screenshot was inside a table, where it didn't display properly | Moved it out of the table |
| AI review | The Week 4 README was cut off part-way through | Rebuilt it in full, including the improved-signature results, the going further sections, the security analysis and the references |
| AI review | Week 7 said I scanned scanme.nmap.org once, but the notebook scanned it twice | Corrected Week 7 and the ethics section of the main README to say ports 1–100 were scanned twice, once each way, to compare timings |
| AI review | The Week 7 row in the weekly log had no link, and the main README still had template bullets | Added the links and deleted the old template bullets |
| AI review | The third-party table was out of date | Added lsof and psutil (Week 4), and crt.sh, Google's DNS-over-HTTPS and IANA WHOIS/RDAP (Week 7) |
| AI review | Leftover report.html templates and zip copies in the repository | Deleted them, and added *.zip to .gitignore |
| AI review | The career readiness reflection only described what I learned from my partner | Added my partner's takeaways and trimmed elsewhere to stay near 150 words |

One change wasn't a response to feedback: I chose not to take screenshots for the entries I wrote last (Weeks 4, 7, 8 and 9). Instead, each one says which saved notebook outputs are the evidence and when they were run, and its tables are copied from those outputs.

## 4. Problems and debugging
- A plain equality check lets "publicAccess": "yes" through. In Python, "yes" == True is simply false, so a public bucket recorded as text looks private, and nothing goes wrong to warn you. The naive checker in Task 5 shows exactly this: it passed stringBoolean.json with no findings. My equality checks use sameType, which refuses to compare values of different types (true is not "yes", 0 is not "0") and raises CannotEvaluate, which the engine turns into a CHK-001 finding.
- Checking only for exit code 1 isn't enough for the "vulnerable dataset must be blocked" gate, because a Python crash also exits with 1, so a broken checker could pass. The step deletes any old report first, then requires exit code 1 and a freshly written report with high findings. To test the test, the notebook's task 4b runs the step against a copy of checker.py changed so it always exits 0, the most dangerous bug a gate can have: the real checker passes, and the broken copy fails the step with "expected exit 1 and high findings, got exit 0".
- In a fresh CI checkout the reports folder doesn't exist, so checker.py creates it before writing the JSON report.
- A plain MFA rule would flag ci-deploy, a service account that logs in with a key and can't use MFA. Rather than add an exception in code, the rule in rules.json has a second condition (type equals human), and Task 2 shows ci-deploy passing CLD-006. Handling it with data was the point of Task 4.
- Rules combine conditions with AND only. If the first condition doesn't match, the later ones aren't checked, so a missing field in a later condition is never noticed for that resource. That's correct for "only human users need MFA", but it means a rule's condition order matters. I'd want OR and NOT, and a test for every rule, before trusting it with more rules.
- GitHub only runs workflows from .github/workflows at the top of the repository, so the workflow file lives there rather than in the Week 8 folder, and its steps run from inside Week 8.

## 5. Going further
- JSON findings with stable rule IDs, three-rule unit tests, fail-closed tests and a GitHub Actions workflow: Tasks 2, 5 and 6.
- Correctness and speed at scale: the lecture says IoT security has to work across huge numbers of devices. I generated a seeded fleet of 5,000 devices and 1,000 buckets, with misconfigurations injected at known rates, and checked that the checker's counts matched the injected counts exactly:

| rule | injected | reported |
|---|---|---|
| CLD-001 public bucket | 48 | 48 |
| CLD-002 unencrypted bucket | 98 | 98 |
| IOT-001 default credentials | 387 | 387 |
| IOT-002 telnet | 212 | 212 |
| IOT-003 unsigned updates | 762 | 762 |
| IOT-004 old firmware | 3,459 | 3,459 |
| IOT-005 no TLS | 600 | 600 |
| IOT-006 wrong network | 312 | 312 |

  33,000 rule checks produced 5,878 findings in 0.018 s, about 1.8 million checks per second, and every count matched. Speed isn't the hard part for a scanner like this. Getting accurate data in is.

## 6. Security analysis
### Strengths
- It fails closed. Bad input, missing sections, wrong types, invalid address ranges and broken rules all become findings and a failing exit code. In the comparison, the naive version let all ten bad inputs through.
- The rules are data with stable IDs, owners and references, so adding a check didn't change the engine, and every finding says who has to fix it and why.
- It's tested and runs on every push: 16 unit tests, plus gates that check the checker in both directions (a vulnerable dataset must fail and the fixed one must pass), so a change that makes it miss things, or flag everything, is caught.
- It was accurate on my data: no false positives on the seven clean resources, including three that a cruder rule would have flagged, and exact counts on 6,000 generated resources.

### Limitations
- It checks a made-up JSON file, not a real account. Real scanners read the configuration from the cloud provider's APIs or from infrastructure-as-code files such as Terraform. My results are only as good as the file.
- 18 rules is tiny. The lecture's CIS Benchmarks and services like AWS Config and Azure Policy have hundreds.
- Each rule looks at one resource on its own. Real risk often comes from combinations: a security group only matters if it's attached to a server with a public address, and a bucket can be blocked from public access at account level. Capital One's breach was exactly such a combination, a firewall flaw plus an over-permissive role.
- It's a snapshot. A setting changed five minutes after the scan isn't seen until the next one.
- There's no way to record an accepted risk. legacy-sg counts twice, and a bucket can only be excused with a field in the data, when it should be a reviewed exception with a reason and an expiry date.

### What an attacker could still do
- Change the data rather than the system. The checker believes the inventory, so a device that isn't listed, or a config file edited to look compliant, is invisible to it. Shadow IT is outside its view completely.
- Change the rules. Anyone who can push to the repository can weaken rules.json, and the CI gate runs the rules from the same commit. The repository needs branch protection, required checks and review of rule changes, or the gate only protects against accidents.
- Push past the gate. A failing check only blocks anything if the branch requires it to pass. Without that setting, CI reports the problem but nothing stops the merge.
- Use what was found before it's fixed. A report doesn't change a default password. Until someone acts, lobby-camera is still a Mirai target.

### CIA
- Confidentiality: public buckets, an internet-facing unencrypted database, telnet and plain MQTT all expose data.
- Integrity: unsigned firmware, admin rights everywhere and a user without MFA let an attacker change things and make them stick. A fail-open checker damages the integrity of the security process itself, because its reports can't be trusted.
- Availability: backups switched off, and IoT devices that can be recruited into DDoS botnets.
- The checker itself only reads the data. It can't break anything, which is why it's safe to run on every push.

### Design principles
- Fail-safe defaults: unverifiable means a finding (Task 5).
- Least privilege: CLD-008 flags full admin rights, and the CI workflow itself only asks for read access to the repository.
- Defence in depth: the IoT rules overlap on purpose. A camera on the IoT VLAN (IOT-006) with TLS (IOT-005) is still protected if one control slips.
- Economy of mechanism: the engine is about 260 lines with seven operators, small enough to test properly, and complexity lives in reviewable data.
- Open design: the rules are readable JSON, so anyone can see exactly what is and isn't checked, which also makes the gaps clear.

## 7. Reflection
What my toy has in common with real configuration scanners is the shape:
- rules kept separate from the engine, each with an ID, severity and remediation
- a machine-readable report
- an exit code that can fail a build
- a mapping to a reference (the lecture and the OWASP IoT Top 10 here, where real tools use the CIS Benchmarks)

Tools like Checkov and Prowler, and services like AWS Config, follow this pattern, which is why the lecture lists configuration scanning and automated compliance checks as standard practice. What's missing is everything that makes them hard:
- collecting the real configuration from APIs or infrastructure code
- hundreds of rules, maintained by people who follow each provider's changes
- reasoning across resources
- continuous monitoring rather than a snapshot
- reviewed exceptions, and a history of when each finding appeared and was fixed

The lesson I'll keep is the fail-closed one. I didn't expect the obvious way of writing a checker to be so wrong: get() with a default looks like defensive programming, but in a security tool it turns "I don't know" into "it's fine". stringBoolean.json shows how easily it happens: "yes" == True is simply false in Python, and only a test written to break the checker brings that out. The shared responsibility model also became concrete once every rule had to name an owner. Most findings belonged to the customer, and the ones that didn't, like unsigned firmware, were the ones the customer can't fix at all, only work around. The lecture's closing slide makes the same point: security is shared across manufacturers, providers, developers and users.

The marking criteria from the seminar, and the AI reviews of my drafts against them, changed how I document more than what I build. The review comments were mostly about accuracy: a placeholder left in, a scan count that didn't match the notebook, a README cut off halfway. Each one was small, but each made the rest of the work harder to trust. Since then:
- every claim in a README points to a saved output, and the tables are copied from those outputs, not written from memory
- I check numbers such as scan counts against the notebook
- I search for template text before pushing
- I write up problems in more detail, because the marking criteria reward debugging and alternatives, and those were often the most interesting parts of the work

It's the same idea as this week's checker: a report you can't trust is worse than no report.

## References
- Networks and Systems Security (2026) IoT and Cloud Security lecture and Week 8 assessment feedback seminar. Goldsmiths, University of London.
- OWASP (2018) Internet of Things Top 10. Available at: https://owasp.org/www-project-internet-of-things/
- Amazon Web Services (n.d.) Shared Responsibility Model. Available at: https://aws.amazon.com/compliance/shared-responsibility-model/
- Antonakakis, M. et al. (2017) Understanding the Mirai Botnet. 26th USENIX Security Symposium. Available at: https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/antonakakis
- Department for Science, Innovation and Technology (2024) Regulations: consumer connectable product security. Available at: https://www.gov.uk/guidance/regulations-consumer-connectable-product-security
- Saltzer, J. H. and Schroeder, M. D. (1975) The Protection of Information in Computer Systems. Proceedings of the IEEE, 63(9), pp. 1278–1308.
- Center for Internet Security (n.d.) CIS Benchmarks. Available at: https://www.cisecurity.org/cis-benchmarks
- GitHub (n.d.) Workflow syntax for GitHub Actions. Available at: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- Python Software Foundation (n.d.) unittest – Unit testing framework. Available at: https://docs.python.org/3/library/unittest.html
- Bridgecrew (n.d.) Checkov. Available at: https://www.checkov.io/
- Prowler (n.d.) Prowler: open source cloud security. Available at: https://github.com/prowler-cloud/prowler