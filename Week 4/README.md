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
- Improved patterns and a heuristic score, on the same 12 samples (beyond the sheet). The improved patterns look for combinations and hiding tricks instead of single calls:
  - exec or eval given decoded data
  - \_\_import\_\_ called with a string
  - getattr on \_\_builtins\_\_
  - "ex" + "ec" string building

  The heuristic adds up weighted clues and only reports a total of 5 or more.
- Code: sigscan.py (improvedSignatures, heuristicScore); week4exercises.ipynb, section 3
- What the result shows:

| method | TP | FP | FN | TN | precision | recall | false positive rate |
|---|---|---|---|---|---|---|---|
| sheet signatures | 1 | 5 | 4 | 2 | 0.17 | 0.2 | 0.71 |
| improved patterns | 5 | 1 | 0 | 6 | 0.83 | 1.0 | 0.14 |
| heuristic score of 5 or more | 4 | 1 | 1 | 6 | 0.80 | 0.8 | 0.14 |

  - The improved patterns caught all five droppers, including the obfuscated one and the three XOR copies, and stopped flagging the four benign files that only had ordinary calls.
  - The decoy still fooled both improved methods. It contains the suspicious strings without doing anything, and text matching can't tell the difference.
  - The heuristic missed the plain dropper, which scored 4, just under the threshold.
  - I wrote the improved patterns after seeing my samples, so these figures flatter them. A fair test would use malware they weren't designed around.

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
- When I first tested section 2 (an earlier run, so it isn't in the saved output), even my honest edit to app.py kept its old timestamp, so it looked as if a normal edit had fooled the timestamp check. I printed the raw timestamps and found the CSV stores times to the second, and the edit had happened in the same second as the baseline. I fixed it by pausing 1.1 seconds before making the changes; the pause is the first line of section 2's edit cell. I considered storing nanosecond timestamps instead, but they're still metadata an attacker controls, so it wouldn't change the conclusion.
- psutil.net_connections() needs root on macOS and fails with AccessDenied otherwise. The monitor uses lsof there instead, which without sudo only shows my own processes. Running the monitor as root would let it see everything, but it would also make the monitor itself a high-value target, a least-privilege trade-off.
- Scanning my own portfolio, the scanner flagged its own code. sigscan.py contains the sheet's signatures as strings ("import os"), and the Week 4 notebook contains the dropper samples as text, so every method flagged it. Real antivirus has the same problem with security tools and test files. I skipped the lab samples folder but kept the notebook in the count, so the false-positive figures are honest.
- My first idea was to keep the HMAC key next to the baseline, which would have been pointless, since anything able to edit the baseline could read the key too. The key lives in my home folder (~/.nssec_week4_hmac.key) with permissions only I can read, outside the repository. The repository's .gitignore already blocks *.key, and it also blocks *.log, so restore.log and monitor.log aren't committed; their contents appear in the notebook outputs.
- The sheet's eval( pattern matched inside ast.literal_eval(, because the regex has no word boundary. My improved patterns use \b word boundaries and look for combinations of features rather than single calls.

## 5. Going further
- HMAC-signed baseline (notebook 6a):
  - Before the attack the signature was valid.
  - "Malware" then replaced app.py's recorded hash in baseline.csv with the hash of the infected file. The plain check then raised no alert for app.py, so the infection was hidden.
  - The HMAC check failed straight away, because the tampered CSV no longer matched its tag, and it was valid again once the genuine baseline was put back.
  - The baseline is only trustworthy if it's protected. This is the same idea as the audit chain in my mini-project: stored records are only useful if tampering with them can be detected.
- Auto-restore from a clean backup, with logging (notebook 6b):
  - restoreChanges restored app.py, config.ini and report.csv, and quarantined dropper.py (moved, not deleted, so it could still be analysed). A recheck showed every file back to its baseline hash. notes.txt was still flagged as metadata only, correctly.
  - It only restores from a backup copy whose hash matches the baseline. When app.py was infected again and its backup poisoned too, the log shows "restore-refused: backup copy does not match baseline". After the backup was repaired, the restore went through.
  - Every action is in restore.log with a timestamp, so nothing is overwritten silently.
- False-positive rate on a real codebase (notebook 6c): I scanned my own portfolio, 22 code files that are all my own lab work, so every match is a false positive.

| method | files flagged | false positive rate |
|---|---|---|
| sheet signatures | 9 | 0.41 |
| improved patterns | 1 | 0.05 |
| heuristic score of 5 or more | 1 | 0.05 |

  - Seven of the sheet's nine hits were just import os, in Weeks 2, 3 and 4. Another was base64.b64decode in my Week 2 secure receiver, which decodes the received message.
  - The improved patterns and the heuristic each flagged only one file (a false positive rate of 0.05): the Week 4 notebook itself, which contains the dropper samples as text. That's the same problem real antivirus has with security tools and test files.
  - Suggested better patterns:
    - drop import os entirely
    - match exec or eval only when given decoded data (base64, codecs, zlib, marshal, bytes.fromhex)
    - flag \_\_import\_\_ called with a string
    - flag getattr on \_\_builtins\_\_
    - flag "ex" + "ec" style string building
    - flag a socket connection followed by a shell (subprocess, os.dup2, pty.spawn)
- Watch mode (notebook 6d): integrity.watch re-checks every 2 seconds, verifying the HMAC first. A background thread changed notes.txt 3 seconds in. Rounds 1 and 2 reported all files matching, and round 3 (4 seconds in) reported MODIFIED notes.txt. A change is only caught at the next check, so the interval is the window an attacker gets.

## 6. Security analysis
### Strengths
- Hashing caught every content change, including the stealth edit to config.ini that kept its size and had its timestamp reset. It also ignored the timestamp-only touch on notes.txt, so there was no false alarm.
- The HMAC made the baseline tamper-evident. The edit that hid app.py's infection from the plain check was caught straight away.
- The restore is careful. It checks each backup copy against the baseline before using it, and refused the poisoned copy of app.py. It quarantines new files rather than deleting them, and logs every action.
- The improved patterns and the heuristic caught the obfuscated and XOR droppers that the sheet's signatures missed. They also cut false positives on my own code from 9 files to 1.
- The connection monitor looks at behaviour, not code, so a worm that rewrites itself every generation would still be flagged when it fans out.
- The worm simulation put numbers on containment choices instead of guessing, including the finding that failure-based isolation barely slows a subnet scanner.

### Limitations
- The baseline and its key live on the machine they protect. Section 6a showed what happens when malware edits the baseline: it records the infected file's hash as the expected one, and the plain checker reports everything clean. The HMAC stops that, because the CSV can't be changed without the key. But my key is in my own home folder, so malware running as me could read it and re-sign a tampered baseline. Stronger options:
  - keep the key, or the whole baseline, on another machine or on read-only or offline media
  - sign with a private key that never touches the monitored machine, so it only holds the public key for verifying
  - send results to a separate server that only accepts appended entries
- A kernel-level rootkit would defeat the checker completely. My checker trusts the operating system: every read, stat and directory listing goes through system calls, and a kernel rootkit sits underneath them.
  - It can return the original clean bytes whenever a file is read, while the system runs the infected version.
  - It can hide its own files from directory listings.
  - It can fake the timestamps.

  Every hash would match and no new file would appear. The check has to run from somewhere the rootkit doesn't control:
  - boot from trusted external media (a live USB) and hash the disk while the installed system isn't running
  - take the disk out and check it on a clean machine
  - check from the hypervisor, for virtual machines
  - use measured or secure boot with a TPM, which records what loaded before the operating system
- The signatures and heuristic were tuned on samples I wrote myself, so they're likely to overfit. The decoy still fools them, and the heuristic's threshold trades missed droppers against false alarms.
- The monitor's limit of 20 destinations would fire on an ordinary browser or sync client. On macOS without sudo, lsof only shows my own processes.
- Watch mode only notices a change at the next check, so the interval is the attacker's window. It only sees files, not malware running in memory.
- The worm model is simplified: hosts are spread evenly within their subnets, nobody patches during the outbreak, and there are no network delays or bandwidth limits.

### What an attacker could still do
- Infect the system before the baseline is taken, so the baseline trusts the malware.
- Edit integrity.py itself, which isn't in its own baseline. The checker needs protecting too, for example by running it from read-only media.
- Poison the backups. My restore refuses a copy that doesn't match the baseline, but it can't create a clean one.
- Run "fileless" malware entirely in memory, so no file ever changes.
- Use a slow or hit-list worm that stays under every threshold here: under 20 connections, under 15 new destinations a round, and few failed probes.
- Put a few suspicious strings into harmless files, like the decoy, to flood defenders with false alarms.

### CIA
- Integrity: every tool here mainly protects integrity, since malware's first move is usually to change files, and the HMAC protects the integrity of the detector's own data.
- Availability: worms use up bandwidth and CPU, and the restore puts damaged files back into service.
- Confidentiality: droppers usually exist to install something that steals data, and the connection monitor is one of the few checks here that might notice data leaving.

### Design principles
- Defence in depth (which layer each tool is):

| tool | layer | why |
|---|---|---|
| Integrity checker | Detection | finds changes after they have happened |
| HMAC on the baseline | Detection (of attacks on the detector) | stops the evidence being quietly rewritten |
| Auto-restore and quarantine | Recovery (and containment) | puts files back to a known-good state and isolates the dropper |
| Signature and heuristic scanner | Prevention when run on files before they're opened (downloads, email attachments); detection when sweeping existing files | the same tool at a different point in time |
| Connection monitor | Detection | spots worm-like behaviour while it's happening |
| Rate limiting and scan isolation (worm simulation) | Prevention and containment | limit how far an infection spreads |
| Denying ordinary users write access to programs (lecture) | Prevention | the infection can't modify programs in the first place |

- Least privilege: the lecture's advice to deny ordinary users write access to programs is the cheapest defence here, because malware running as me then can't alter system programs. The HMAC key is readable only by my user. The monitor runs without root: it sees less, but it isn't a high-value target itself.
- Separation of privilege: the system being checked shouldn't hold everything needed to fake the check. That's why the key and baseline belong on another machine or on read-only media.
- Fail-safe defaults: the restore refuses a backup it can't verify instead of copying it anyway, and watch mode stops trusting the baseline the moment its HMAC fails.
- Complete mediation: the HMAC is checked on every round, not once at the start, and every restore re-checks the backup's hash.
- Psychological acceptability: a rule set that flagged 41% of my own files would quickly be ignored, so cutting false positives matters as much as catching malware.

## 7. Reflection
The clearest lesson was how little the obvious checks are worth. My stealth edit kept its size and timestamp, so a check based on metadata saw nothing, while touching a file without changing it would have raised a false alarm. The sheet's signature scanner did worse than I expected: on my 12 samples it was wrong more often than right, flagging a safe calculator because ast.literal_eval contains "eval(", and missing every dropper that took ten seconds of effort to disguise. Three copies of the same XOR dropper had three unrelated hashes. That made the lecture's point about polymorphism concrete: anything that matches exact bytes, whether a hash or a regex, is beaten by changing the bytes. The improved patterns and the heuristic score did much better, but I wrote them after seeing the samples, so I'd expect them to do worse on real malware.

The worm simulation gave numbers to the lecture's S-curve and target discovery strategies. Scanning a dense local subnet was worth as much as doubling the scan rate. The containment results surprised me most: isolating hosts after 10 failed probes stopped the random worm at 8%, but barely slowed the local-subnet worm, because it rarely fails. A defence tuned to the noisiest attacker doesn't catch the careful one. My connection monitor has the same weakness: it catches a burst of 30 connections, but not a worm that adds 10 a round.

The HMAC extension changed how I think about the whole lab. Every detector depends on some data it has to trust: the baseline, the backup, the key, even the operating system it asks. When the "malware" edited my CSV, the checker happily reported everything clean, and only the HMAC noticed. A kernel rootkit would sit underneath even that. So defence in depth isn't only about stacking prevention, detection and recovery. Each layer also has to be protected from the thing it's watching, which here means keeping the baseline, the key and ideally the check itself off the machine being checked.

## References
- Networks and Systems Security (2026) Week 4 lecture (Malicious Software) and lab sheet. Goldsmiths, University of London.
- MITRE ATT&CK (n.d.) Indicator Removal: Timestomp (T1070.006). Available at: https://attack.mitre.org/techniques/T1070/006/
- Krawczyk, H., Bellare, M. and Canetti, R. (1997) HMAC: Keyed-Hashing for Message Authentication. RFC 2104. Available at: https://www.rfc-editor.org/rfc/rfc2104
- NIST (2015) FIPS 180-4, Secure Hash Standard (SHS). Available at: https://csrc.nist.gov/pubs/fips/180-4/upd1/final
- Staniford, S., Paxson, V. and Weaver, N. (2002) How to 0wn the Internet in Your Spare Time. Proceedings of the 11th USENIX Security Symposium.
- Williamson, M. M. (2002) Throttling Viruses: Restricting Propagation to Defeat Malicious Mobile Code. Proceedings of the 18th Annual Computer Security Applications Conference (ACSAC).
- NIST (2013) SP 800-83 Rev. 1, Guide to Malware Incident Prevention and Handling for Desktops and Laptops. Available at: https://csrc.nist.gov/pubs/sp/800/83/r1/final
- Python Software Foundation (n.d.) hashlib, hmac and os.utime documentation. Available at: https://docs.python.org/3/library/hashlib.html