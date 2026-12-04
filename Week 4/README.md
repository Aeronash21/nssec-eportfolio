# Week 4 – Malicious Software: Integrity Checking, Signatures and Worms

## 1. Aim
The lab builds the defender's basic tools against malware and tests where each one breaks:
- a SHA-256 file integrity checker that records a baseline and detects modified, deleted and new files
- a signature scanner that searches code for suspicious patterns
- a simulation of how a worm spreads through a network, and which containment measures slow it down
- a monitoring prototype that combines the integrity checker with a check for worm-like network behaviour

Everything "malicious" is simulated. The droppers are inert text files that are never run, the worm is a model made of random numbers, and the monitor was tested only on connections from my notebook to itself on 127.0.0.1.

The evidence for every task is the saved output in week4exercises.ipynb, run on 4 December 2026, which shows each result next to the code that produced it. The tables in this README are copied from those outputs. baseline.csv, baseline.csv.hmac and the worm chart (wormcurves.png) are files the notebook writes itself. I haven't used screenshots.

## 2. Key concepts
- How malware spreads and hides (lecture):
  - Viruses attach themselves to other programs, worms copy themselves across the network without help, and trojans pose as something useful.
  - To avoid detection, malware uses concealment. Encryption hides the body until it runs. Stealth hides the changes it makes, for example with a rootkit. Polymorphic malware changes how each copy looks. Metamorphic malware rewrites its own code.
- File integrity checking: a cryptographic hash such as SHA-256 is a fingerprint of a file's contents. Change one byte and the hash changes completely, and it isn't feasible to make a different file with the same hash. So a baseline of hashes taken when the system is known to be clean shows exactly which files have changed since.
- Why timestamps and file sizes can't be trusted for detection: both are metadata, and anyone who can write to a file can also set them.
  - Attackers reset a file's modified time after editing it (MITRE ATT&CK calls this Timestomp, T1070.006), and in my run os.utime did exactly that in one line. Keeping the size the same is just as easy: replace text with text of the same length, or pad the file.
  - My stealth edit to config.ini left both the size and the timestamp unchanged, so a size/timestamp check said "no change". The hash still caught it.
  - Timestamps also change for innocent reasons. Touching notes.txt changed its timestamp with no change to the content, which a size/timestamp check would report as a false alarm.
  - A hash depends only on the content, so it avoids both problems.
- Signature-based detection, and why a match is a lead rather than proof:
  - A signature is a pattern known to appear in malicious code, such as exec( next to base64.b64decode. Matching is fast and explains itself ("this line matched this rule").
  - But a pattern only shows that some text is present, not what the code does with it or whether it ever runs. In my samples, eval( matched inside ast.literal_eval(, the safe alternative to eval. exec( matched a comment warning people not to use exec(. And a decoy file containing all five signatures as plain strings, doing nothing at all, triggered every rule.
  - A match tells an analyst where to look. Proof needs context, such as what the code does, where it came from and whether it actually runs.
- Heuristic and behavioural detection, and what they cost:
  - Heuristic detection scores combinations of suspicious features instead of exact strings: decoding data and then executing it, looking up a builtin by name, building "exec" out of pieces. That caught the obfuscated and XOR-encoded droppers that no sheet signature matched.
  - Behavioural detection ignores what the code looks like and watches what it does: files changing, a process suddenly opening connections to many new addresses. Polymorphic and metamorphic malware can change its appearance, but it still has to behave maliciously.
  - Heuristics depend on a threshold. At my threshold of 5, the plain dropper scored 4 and was missed, while the decoy scored 5 and was flagged. They also need tuning, and an attacker who knows the rules can stay just under the limit.
  - Behavioural detection only fires once the code is running, so some damage may already be done. It also needs constant monitoring or a sandbox, which costs CPU, memory and analyst time.
- False positives and false negatives: a false positive is an alarm on something benign, and a false negative is malware that isn't flagged. Three measures summarise them:
  - Precision: how many alarms were real.
  - Recall: how much of the malware was caught.
  - False positive rate: how much benign code raised an alarm.
- HMAC: a hash computed with a secret key (RFC 2104). Without the key, nobody can produce a valid tag for a changed file. Checking the tag with a constant-time comparison stops an attacker learning it byte by byte from timing differences.
- How worms spread (lecture):
  - Worms find targets by random scanning, a pre-built hit list, topological information on infected hosts (such as address books or known hosts), or by scanning their own local subnet.
  - Spread follows an S-shaped (logistic) curve: a slow start, very fast spread once many hosts are infected, and a slow finish as vulnerable hosts run out.
  - Containment works by slowing the scanning (rate limiting, also called virus throttling) or by spotting the scanning and cutting off the host.

## 3. What I did
### Task 1 – Build a file integrity baseline
- Created a test folder with five ordinary files: notes, a config file, a CSV report, a Python script, and a binary file standing in for an executable. integrity.py hashes each file with SHA-256, reading in 64 KB chunks so large files don't fill memory. It writes one CSV row per file with the name, hash, size, last-modified time and the time it was recorded. I also signed the baseline with an HMAC and kept a clean backup copy for later sections.
- Code: integrity.py (hashFile, createBaseline); week4exercises.ipynb, section 1
- What the result shows: an extract of baseline.csv (hashes shortened here):

| file | sha256 | size (bytes) | modified (UTC) |
|---|---|---|---|
| app.py | 284da2a5a6dfb0dd... | 44 | 2026-12-04 17:00:20 |
| config.ini | c8ca8933691458c8... | 35 | 2026-12-04 17:00:20 |
| notes.txt | 7ee08b2d3bfb39fc... | 60 | 2026-12-04 17:00:20 |
| program.bin | c1c10a74a227a912... | 4096 | 2026-12-04 17:00:20 |
| report.csv | dea7a7335689b076... | 28 | 2026-12-04 17:00:20 |

### Task 2 – Detect suspicious changes
- After the baseline, I made the three changes the sheet asks for (modify, delete, add). I added two more to test the metadata: a stealth edit that keeps the size and resets the timestamp, and a timestamp touch with no change to the content. checkIntegrity compares a fresh snapshot with the baseline. It also records whether the size or timestamp changed, so I could see what a metadata-only checker would have concluded.
- Code: integrity.py (snapshot, checkIntegrity, alerts); week4exercises.ipynb, section 2
- What the result shows:

| file | what I did | hash check | size/timestamp check |
|---|---|---|---|
| app.py | appended a line, like a virus adding itself to a program | modified | changed |
| report.csv | deleted it | deleted | deleted |
| dropper.py | dropped a new file | new | new |
| config.ini | same-length edit (debug = false to debug = TRUE!), then reset the timestamp with os.utime | modified | no change (missed) |
| notes.txt | touched the timestamp, content identical | metadata only, no alert | changed (false alarm) |
| program.bin | left alone | unchanged | no change |

  The checker raised four alerts: modified app.py, modified config.ini, new dropper.py and deleted report.csv. It caught all three required cases, plus the stealth edit that a size and timestamp check would have missed. It also didn't raise a false alarm for the file whose timestamp moved without its content changing.

### Task 3 – Signature-based detection
- Wrote 12 labelled samples: 7 benign files and 5 simulated droppers. A dropper's "payload" is base64 for print("simulated payload"). Each one starts with a line that stops it running, and the scanner only reads them as text.
  - Two droppers are written to avoid the sheet's patterns. One builds "exec" from "ex" + "ec" and imports base64 by name.
  - Three are XOR-encoded copies with a different key and different variable names each time, a small version of polymorphism.
- I ran the sheet's five signatures (eval(, base64.b64decode, socket.connect, exec(, import os) over every sample.
- Code: sigscan.py (SIGNATURES, scanFile, confusion); week4exercises.ipynb, section 3
- What the result shows:

| file | really malicious? | sheet signatures matched | outcome |
|---|---|---|---|
| backup_tool.py | no | import os | false positive |
| icon_loader.py | no | base64.b64decode (decodes an embedded icon) | false positive |
| calculator.py | no | eval( (inside ast.literal_eval) | false positive |
| style_guide.py | no | exec( (in a comment saying never to use it) | false positive |
| decoy.py | no | all five, as plain strings | false positive |
| health_check.py | no | none | true negative |
| plain_math.py | no | none | true negative |
| dropper_plain.py | yes | base64.b64decode, exec( | true positive |
| dropper_obfuscated.py | yes | none | false negative |
| dropper_xor_v1.py | yes | none | false negative |
| dropper_xor_v2.py | yes | none | false negative |
| dropper_xor_v3.py | yes | none | false negative |

  - Overall: 1 true positive, 5 false positives, 4 false negatives and 2 true negatives. That's a precision of 0.17, recall of 0.2 and a false positive rate of 0.71: most alarms were wrong, and most of the malware got through.
  - The three XOR copies do exactly the same thing, but their SHA-256 hashes are completely different (4ab75b75..., 236e3b5b..., 568c6fd4...), so a blocklist of known-bad hashes would miss them as well.
  - health_check.py really does open a socket, but it calls its variable s, so s.connect( doesn't match socket.connect. Signatures depend on exact spelling, which works against them for malware too.

### Task 4 – Worm propagation simulation
- wormsim.py models a /20 network: 4,096 addresses in 16 subnets. 1,000 hosts are packed into 5 of the subnets and the rest are empty, like a real organisation's address space. 35% of hosts (350) are vulnerable. One host starts infected, and every step each infected host probes some addresses. A probe that hits a vulnerable, uninfected host infects it.
- I compared:
  - 2 and 4 probes per step
  - random scanning against local-subnet scanning (75% of probes in the host's own /24)
  - two containment measures: rate limiting to 1 probe per step, and isolating a host after 10 failed probes
- Each curve is the average of 20 runs over 60 steps.
- Code: wormsim.py; week4exercises.ipynb, section 4
- What the result shows:

| case | steps to infect 50% | steps to 90% | infected after 60 steps |
|---|---|---|---|
| random, 2 probes per step | 39 | 54 | 96% |
| random, 4 probes per step | 21 | 29 | 100% |
| local subnet, 2 probes per step | 20 | 28 | 100% |
| random 4, rate limited to 1 per step | never | never | 26% |
| random 4, isolated after 10 failures | never | never | 8% |
| local subnet 4, isolated after 10 failures | 13 | never | 87% |

![Worm spread over 60 steps: doubling the scan rate, random vs local subnet, and containment](wormcurves.png)

  - Every uncontained run follows the S-curve from the lecture: almost nothing for the first 10 steps, then a steep rise, then a slow finish as vulnerable hosts run out.
  - Doubling the scan rate roughly halved the time to infect half the vulnerable hosts (39 to 21 steps), because new infections each step are proportional to infected hosts multiplied by probes.
  - Local-subnet scanning at 2 probes did as well as random scanning at 4. Random probes land in the 11 empty subnets about 69% of the time, while a host's own subnet is densely packed with targets.
  - Rate limiting held the worm to 26% after 60 steps.
  - Scan detection stopped the random worm at 8%. A random scanner misses more than 90% of the time, so it reaches 10 failures in about three steps, usually before it has infected even one other host.
  - The same detection only slowed the local-subnet worm, which still reached 87%, because it fails far less often. A threshold tuned to catch noisy scanners lets careful ones through.

### Task 5 – Countermeasure design: monitoring prototype
- monitor.py builds on the integrity checker and adds a network check. It lists established TCP connections, using lsof on macOS and psutil elsewhere, and counts how many different remote addresses each process is connected to. A process connected to more than 20 at once, or reaching more than 15 new ones since the last check, is flagged, because fanning out like that is how a scanning worm behaves. Each round it also checks the baseline's HMAC and runs the integrity check. Every alert is written to monitor.log as a JSON line.
- To test it without touching anything outside my machine, the notebook opened 30 listeners on 127.0.0.1 and connected to each one.
- Code: monitor.py (checkConnections, monitorOnce); week4exercises.ipynb, section 5
- What the result shows:
  - With normal activity there were no alerts.
  - During the burst it raised "too many outbound connections: Python (31)" and "rapid fan-out to new destinations: Python (30)". It also raised four file integrity alerts, because Task 2's changes hadn't been restored yet.
  - The count was 31 rather than 30 because the Python process already had one connection open, probably the notebook kernel's own link to the editor. Normal background traffic counts too, so the thresholds can't be set too low.
- Sensitivity vs false positives: a web browser, cloud sync client or video call can easily hold more than 20 connections, so on a real machine this rule would fire on ordinary software. Making it usable would take a learned "normal" level for each program, or an allowlist, at the cost of a blind spot if malware hides inside an allowed process.
- How an attacker would evade it: scan slowly (10 new addresses per round never triggers the rule), spread connections across several processes, or avoid scanning altogether by using a hit list or the infected host's own address book. A single quiet connection that sends data out wouldn't trigger anything.

## 4. Problems and debugging
- When I first tested section 2, even my honest edit to app.py kept its old timestamp, so it looked as if a normal edit had fooled the timestamp check. I printed the raw timestamps and found the CSV stores times to the second, and the edit had happened in the same second as the baseline. I fixed it by pausing 1.1 seconds before making the changes. I considered storing nanosecond timestamps instead, but they're still metadata an attacker controls, so it wouldn't change the conclusion.
- psutil.net_connections() needs root on macOS and fails with AccessDenied otherwise. The monitor uses lsof there instead, which without sudo only shows my own processes. Running the monitor as root would let it see everything, but it would also make the monitor itself a high-value target, a least-privilege trade-off.
- Scanning my own portfolio, the scanner flagged its own code. sigscan.py contains the sheet's signatures as strings ("import os"), and the Week 4 notebook contains the dropper samples as text, so every method flagged it. Real antivirus has the same problem with security tools and test files. I skipped the lab samples folder but kept the notebook in the count, so the false-positive figures are honest.
- My first idea was to keep the HMAC key next to the baseline, which would have been pointless, since anything able to edit the baseline could read the key too. The key lives in my home folder (~/.nssec_week4_hmac.key) with permissions only I can read, outside the repository. The repository's .gitignore already blocks *.key, and it also blocks *.log, so restore.log and monitor.log aren't committed; their contents appear in the notebook outputs.
- The sheet's eval( pattern matched inside ast.literal_eval(, because the regex has no word boundary. My improved patterns use \b word boundaries and look for combinations of features rather than single calls.

## 5. Going further
- HMAC-signed baseline:
  - Before the attack the signature was valid.
  - "Malware" then replaced app.py's recorded hash in baseline.csv with the hash of the infected file. The plain check then raised no alert for app.py, so the infection was hidden.
  - The HMAC check failed straight away, because the tampered CSV no longer matched its tag, and it was valid again once the genuine baseline was put back.
  - The baseline is only trustworthy if it's protected. This is the same idea as the audit chain in my mini-project: stored records are only useful if tampering with them can be detected.
- Auto-restore from a clean backup, with logging:
  - restoreChanges restored app.py, config.ini and report.csv, and quarantined dropper.py (moved, not deleted, so it could still be analysed). A recheck showed every file back to its baseline hash. notes.txt was still flagged as metadata only, correctly.
  - It only restores from a backup copy whose hash matches the baseline. When app.py was infected again and its backup poisoned too, the log shows "restore-refused: backup copy does not match baseline". After the backup was repaired, the restore went through.