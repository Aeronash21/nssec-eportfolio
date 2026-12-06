# Week 6 – Static Analysis of a Windows Executable

## 1. Aim
The lab triages a Windows executable without running it: identifying it by its hashes, pulling out readable strings, reading its PE structure and imports, measuring section entropy, and writing YARA rules to recognise it. The sample is Sysinternals Process Monitor (Procmon) 4.13, a legitimate Microsoft tool, so every step can be practised safely. The goal is to see what each technique reveals and where it would mislead on real malware. Everything is combined into one triage pipeline that outputs IOCs and a JSON report.

## 2. Key concepts
- What static analysis does in triage, and its limits: static analysis examines a file without executing it, using hashes, strings, headers, imports, entropy and signatures. It's fast, safe and scales to thousands of files, so it's the first pass that decides whether a file is known-good, known-bad, or needs deeper (dynamic) analysis in a sandbox. Its limit is that it only sees what's on disk. Packing compresses or encrypts the real program, so the analyst only sees the small unpacking stub. Obfuscation hides strings until runtime. Resolving APIs at runtime hides the real imports. And a one-byte change defeats hash matching entirely.
- Why imports are "hypotheses, not verdicts": the import table lists functions a program can call, not what it actually does or why. Legitimate tools import the same powerful APIs as malware. Procmon has to talk to a kernel driver, adjust privileges, open other processes and edit the registry, so its imports look alarming out of context. Malware can also hide its real imports by resolving them at runtime with LoadLibrary and GetProcAddress, so a short, innocent-looking import list proves nothing either. Imports suggest what to check next, usually by watching the program run.
- What section entropy tells you, and why: Shannon entropy measures how unpredictable the bytes are, from 0 (every byte the same) to 8 bits per byte (every value equally likely). Machine code has structure and usually sits around 6–6.5, while text and tables are lower. Compressed or encrypted data looks random, so it sits close to 8. A section at 7.2 or above suggests packed or encrypted content, but compressed images, archives and installers are also high, so entropy narrows the question without answering it.
- Hashes and the avalanche effect: MD5, SHA-1 and SHA-256 give a fingerprint of the file that can be looked up in threat intelligence like VirusTotal. Changing a single bit changes about half the output bits, which makes hashes perfect for exact identification but useless for spotting slightly modified variants. MD5 and SHA-1 are broken for collision resistance, so SHA-256 is the one to rely on.
- ASCII vs UTF-16LE strings: Windows stores most text internally as UTF-16LE (each character followed by a zero byte), so a plain ASCII search misses UI text, registry paths and version information. Both searches are needed.
- PE structure: a DOS header starting with MZ points to the PE header, which holds the machine type, compile timestamp, entry point, image base and a table of sections (.text for code, .rdata for read-only data, .data, .rsrc for resources, .reloc for relocations). The import table names the DLLs and functions the program uses.
- YARA: a rule language for matching files by strings, byte patterns and structure (for example "is a PE and imports X"). Good rules are specific enough to avoid false positives and general enough to catch variants.
- Indicators of compromise (IOCs): observable artefacts such as hashes, URLs, domains, IPs, registry keys and file paths that can be searched for across an organisation or shared as threat intelligence.

## 3. What I did
### Task 1 – Download Procmon and compute MD5, SHA-1 and SHA-256
- Downloaded ProcessMonitor.zip from the official Sysinternals page and unzipped it into samples/ (git-ignored, so Microsoft's binaries are never committed). getHashes() reads each file in 64 KB chunks and updates all three hashes at once, so large files don't have to fit in memory. I searched the SHA-256 on VirusTotal, which looks the hash up without uploading the file.
- Code: week6exercises.ipynb, section 1
- What the result shows:

| File | Size (bytes) | MD5 | SHA-256 |
|---|---|---|---|
| Procmon.exe | 4,260,144 | dcf6fa094db38da96926ca0399e80b63 | 92725ab527576eca667bd9284004a516f32fa6ac6550376b91bb7a54efbe0df8 |
| Procmon64.exe | 2,238,760 | ae6729d09bf467666e6f9a5323bf263a | aa0b10e936feea464348695f8a85a2dcafd2cb3dabd1d47d8a57e7594783b27b |
| Procmon64a.exe | 2,307,360 | f5c0cbb72274387f33e45256b8e696d6 | 0ce28008e3509a2c8820909b6d1339ac81649236e572dd4347803784d97a6389 |

  The SHA-1 of Procmon.exe is b668c2457efc276ba4e4e42ea6b7e17de335678a. On VirusTotal, the SHA-256 of Procmon.exe returned 0/66 detections and signature details for Microsoft Corporation. A known hash with no detections and a valid Microsoft signature is strong evidence the file is the real tool.
  
  ![VirusTotal result for Procmon.exe](evidence/task1-virustotal.png)
  ![VirusTotal: every security vendor reports Procmon.exe as undetected](evidence/task1-virustotal-detections.png)

### Task 2 – Show the avalanche effect
- Copied Procmon.exe to procmonModified.exe and flipped the lowest bit of the byte at offset 2,130,072 (0x00 → 0x01), then hashed both files.
- Code: week6exercises.ipynb, section 2
- What the result shows:

| Algorithm | Original | Modified | Bits changed |
|---|---|---|---|
| MD5 | dcf6fa094db38da96926ca0399e80b63 | d57548f5ba69c6f1e518aedebabfaa96 | 68/128 (53%) |
| SHA-1 | b668c2457efc276ba4e4e42ea6b7e17de335678a | 2a0e4bf4375e4afbb9b459d0520304168f1892b3 | 84/160 (52%) |
| SHA-256 | 92725ab5…e0df8 | 752c47b5…a1e5b | 124/256 (48%) |

  Changing 1 bit out of more than 34 million changed about half the bits of every hash, as the avalanche effect predicts. The hashes share nothing recognisable, so a hash blocklist is defeated by the smallest possible modification. The modified copy still matched every one of my YARA rules (section 5), which is why detection also needs structural methods. It also breaks the Microsoft signature, even though the pipeline still reports a signature block, because the block is still there; it just no longer matches the file.

### Task 3 – Extract strings and pick out interesting artefacts
- Ran the ASCII regex (printable bytes, 4 or more in a row), then added a UTF-16LE pattern (a printable byte followed by a zero byte, repeated) decoded with 'utf-16le'. I compared the two sets, then ran the pipeline's IOC patterns over each.
- Code: week6exercises.ipynb, section 3
- What the result shows: the ASCII search found 26,852 strings and the UTF-16LE search 6,891, with only 35 unique strings found by both (9,948 only in ASCII, 3,088 only in UTF-16LE). The readable ASCII strings are mostly C runtime error messages ("address family not supported", "bad allocation") and ATL helper names. The UTF-16LE ones include Windows API set names (api-ms-win-core-…) and runtime error text.

| Artefact | ASCII | UTF-16LE | Examples |
|---|---|---|---|
| URLs | 17 | 7 | crl.microsoft.com and microsoft.com/pkiops certificate links, schemas.microsoft.com |
| Domains | 6 | 7 | aka.ms, crl.microsoft.com, go.microsoft.com, learn.microsoft.com, msdl.microsoft.com, sysinternals.com |
| IP-like strings | 2 | 0 | 2.0.0.0, 6.0.0.0 (both labelled version numbers) |
| Registry keys | 0 | 21 | HKCU\Software\Classes, HKLM\System\CurrentControlSet, SOFTWARE\Microsoft\Windows |
| File paths | 4 | 10 | %SYSTEMROOT%\Procmon.Pmb, \Device\Harddisk, \Device\Mailslot |
| PDB paths | 4 | 0 | C:\__w\1\s\exe\Win32\Release\Procmon.pdb, …\sys\x64\Release\ProcMonDriver.pdb |
| DLL / driver names | 19 | 20 | ADVAPI32.dll, COMCTL32.dll, COMDLG32.dll |

  Every registry key was found only by the UTF-16LE search, so an ASCII-only tool would have missed all 21. Every domain belongs to Microsoft or Sysinternals: the certificate URLs come from the Authenticode signature, and msdl.microsoft.com is Microsoft's public symbol server. The four PDB paths are left behind by the build server and point to two executables and two driver builds (ProcMonDriver for Win32 and x64), which fits with section 5.

### Task 4 – Inspect the PE structure with pefile
- Read the headers, sections and imports with pefile. On top of the entry point, image base and imports from the sheet, I added the machine type, the compile timestamp (converted with datetime), the subsystem, whether an Authenticode signature block is present, the version information, and each section's name, virtual address, raw size, virtual size and get_entropy().
- Code: week6exercises.ipynb, section 4
- What the result shows: Procmon.exe is a 32-bit (I386) Windows GUI executable compiled on 2 November 2026 at 17:39:14 UTC. Its entry point is 0xaaa30, its image base is 0x400000, and it has 5 sections and a 10,032-byte signature block. The version information reads: CompanyName "Sysinternals - www.sysinternals.com", FileDescription "Process Monitor", FileVersion 4.13, and "Copyright © 1996-2026 Mark Russinovich".

| Section | Virtual address | Virtual size | Raw size | Entropy |
|---|---|---|---|---|
| .text | 0x1000 | 901,610 | 901,632 | 6.54 |
| .rdata | 0xde000 | 238,900 | 239,104 | 4.59 |
| .data | 0x119000 | 105,336 | 30,208 | 4.39 |
| .rsrc | 0x133000 | 3,021,184 | 3,021,312 | 4.87 |
| .reloc | 0x415000 | 56,660 | 56,832 | 6.74 |

  All five are standard compiler sections, the code section sits at a normal 6.54, and nothing comes close to 7.2. .data is larger in memory than on disk because uninitialised variables only get space at runtime, which is normal. .rsrc makes up over 70% of the file, explained in section 5.

  It imports 539 functions from 16 DLLs (imphash bdda4cf97e65f902a900f564a319d8b7). The ones that would look suspicious out of context are:
  - dynamic loading: GetProcAddress and four LoadLibrary variants
  - process and memory: OpenProcess, VirtualAlloc, VirtualProtect
  - privileges: AdjustTokenPrivileges, LookupPrivilegeValueW, OpenProcessToken
  - registry: RegCreateKey, RegSetValue, RegDeleteKey and others
  - network: WSAStartup, socket, connect, plus bind, accept and gethostbyname from WS2_32
  - debugging: IsDebuggerPresent, OutputDebugStringW

  FLTLIB.DLL's FilterConnectCommunicationPort, FilterSendMessage and FilterGetMessage are how a program talks to a file-system minifilter driver, which matches how Procmon captures file activity. Taken together this list could describe a rootkit, but for a monitoring tool it's expected. The networking imports are the least obvious for a local tool, and they'd be the first thing I'd watch in dynamic analysis.

### Task 5 – Write and test YARA rules
- Started with the sheet's rule (any file containing "http"), then wrote four better ones in rules.yar:
  - Sysinternals_Procmon: checks for the MZ header (uint16(0) == 0x5A4D) and the PE signature, then needs 2 of "Process Monitor", "Sysinternals" and "Mark Russinovich", each as ascii and wide.
  - Dynamic_Api_Resolution: uses the pe module to check for LoadLibrary* plus GetProcAddress imported from kernel32.
  - UPX_Packed: looks for UPX0 or UPX1 section names.
  - High_Entropy_Section: uses the math module to flag any section at 7.2 or above.
- I tested all five against the three Procmon builds, the modified copy, Eula.txt, the rule file itself, triage.py and a macOS binary (/bin/ls).
- Code: rules.yar, and week6exercises.ipynb, section 5
- What the result shows:

| File | ContainsHTTP | Sysinternals_Procmon | Dynamic_Api_Resolution | UPX_Packed | High_Entropy_Section |
|---|---|---|---|---|---|
| Procmon.exe | match | match | match | | |
| Procmon64.exe | match | match | match | | |
| Procmon64a.exe | match | match | match | | |
| procmonModified.exe | match | match | match | | |
| Eula.txt | | | | | |
| rules.yar | match | | | | |
| triage.py | match | | | | |
| ls (macOS) | match | | | | |

  - ContainsHTTP matched 7 of the 8 files, including my own rule file, my Python script and a macOS system binary, so as a detection it's useless: 3 clear false positives and no way to tell a real hit from noise.
  - Sysinternals_Procmon matched all four Procmon files and nothing else. rules.yar contains exactly the same strings but didn't match, because the MZ and PE checks rule out anything that isn't a Windows executable.
  - Dynamic_Api_Resolution matched every Procmon build. If this rule were used to hunt malware, those would all be false positives, which shows why imports alone can't give a verdict.
  - UPX_Packed and High_Entropy_Section matched nothing, which is correct: none of these files is packed or has a section above 7.2.
  - The one-bit-modified copy matched the same rules as the original, even though its hashes were completely different.

### Task 6 – Build the integrated triage pipeline and IOC extraction
- triage.py combines everything into one script. For each file it reports:
  - hashes, size and overall entropy
  - ASCII and UTF-16LE string counts
  - IOCs: URLs, domains, IPs, emails, registry keys, file paths and PDB paths
  - PE details: machine, subsystem, compile time, entry point and the section it's in, image base, signature block, version info, a section table with entropy and permissions, imports grouped by notable API category, and the imphash
  - YARA matches, and a list of heuristic indicators
- It accepts files or folders and writes everything to JSON with --json. The IP regex also matches version numbers, so every candidate goes through the ipaddress module: anything with a part over 255 is dropped. Valid ones are labelled as a version number if "version" appears just before them, or if they directly follow a "FileVersion" or "ProductVersion" string. Otherwise they're labelled non-routable (private, loopback, reserved) or public.
- Code: triage.py, run with python3 triage.py samples --json triagereport.json (also called from week6exercises.ipynb, section 6)
- What the result shows: Procmon.exe's overall entropy is 5.43, and the IOCs are all Microsoft or Sysinternals domains, certificate URLs, registry keys and device paths. Both IP-like strings, 2.0.0.0 and 6.0.0.0, were correctly labelled as version numbers. These are valid IP addresses, so the ipaddress check alone wouldn't have caught them; the "version" context did. The pipeline raised 3 indicators: LoadLibrary + GetProcAddress, and the Dynamic_Api_Resolution and Sysinternals_Procmon YARA matches. The batch run over samples/ wrote all five reports to triagereport.json. Each Procmon build raised the same 3 indicators and carries a signature block, and Eula.txt was correctly identified as not a PE file.

### Task 7 – Triage report: Procmon.exe

| | |
|---|---|
| Sample | Procmon.exe (Process Monitor 4.13), 4,260,144 bytes |
| SHA-256 | 92725ab527576eca667bd9284004a516f32fa6ac6550376b91bb7a54efbe0df8 |
| Imphash | bdda4cf97e65f902a900f564a319d8b7 |
| Source | Official Sysinternals download page (Microsoft) |
| Type | 32-bit Windows GUI executable, compiled 2 November 2026 |
| Signature | Authenticode block present (10,032 bytes). VirusTotal verifies it as a valid signature: signer Microsoft Corporation, via Microsoft Code Signing PCA 2024 and Microsoft Root Certificate Authority 2011 |
| VirusTotal | 0/66 detections |
| Verdict | Benign |

![VirusTotal signature details: signed file, valid signature, signer Microsoft Corporation](evidence/task1-virustotal-signature.png)

Evidence for the verdict:
- The file came from Microsoft's official page and is signed. The extracted certificate URLs point to Microsoft's own code signing and timestamping authorities.
- All five sections have standard names, the entry point is in .text, and no section is above 6.74 entropy, so there are no signs of packing.
- It imports 539 functions directly from 16 standard Windows DLLs, not a handful resolved at runtime.
- The version information, strings and PDB paths consistently identify it as Process Monitor by Sysinternals. Every domain and URL belongs to Microsoft, and both IP-like strings are version numbers.
- The powerful imports (driver communication through FLTLIB, privilege adjustment, process access, registry editing) match the documented purpose of a system monitoring tool.
- The large .rsrc section is explained by the embedded 64-bit build, which is itself a signed Procmon file (section 5).

What I would expect to see differently in malware:
- Packing: one or two sections with entropy close to 8, non-standard names (UPX0/UPX1, random names, or blank names), raw size 0 but a large virtual size, and the entry point in the last section instead of .text.
- Very few imports, typically LoadLibrary, GetProcAddress, VirtualAlloc or VirtualProtect, used to rebuild the real import table at runtime.
- Few readable strings, or strings that are clearly encoded (long base64 blobs, XOR-scrambled text), plus hard-coded IPs, domains or URLs that don't belong to the vendor.
- No signature, a self-signed one, or one from an unrelated company, and an implausible compile timestamp.
- Imports that only make sense together for an attack, such as OpenProcess + VirtualAllocEx + WriteProcessMemory + CreateRemoteThread (code injection).

## 4. Problems and debugging
- The IP regex also matches version numbers. 2.0.0.0 and 6.0.0.0 in Procmon are valid IPv4 addresses, so ipaddress alone doesn't catch them. While testing on other Windows executables first (those runs aren't in the saved output), a version-resource value (1.1.0.14) came out as a "public IP" because it's stored as a separate UTF-16 string straight after "FileVersion". I now label a candidate as a version number if "version" appears in the 20 characters before it, or if the previous string ends in "version". Candidates with a part over 255 (like 999.1.1.1) are rejected by ipaddress.
- URLs taken from the signature's certificates carry stray bytes on the end, like .crl0^, .crl0Z and .crt0, because the next bytes in the certificate data happen to be printable characters. My URL pattern stops at whitespace and quotes, not at the end of the file name, so a fix would be to cut URLs at known extensions (.crl, .crt, .htm) or parse the certificate properly.
- A bare-domain regex would treat every DLL name (kernel32.dll) as a domain, so I only take domains from URLs.
- The first version of the Windows path pattern (on an earlier run, not in the saved output) matched random byte sequences like X:\:`:d:h:l:, so it now requires a letter, digit or $ % . straight after the drive letter. Registry keys and paths also picked up trailing commas from surrounding text, which I strip.
- The pipeline counts a match on my Sysinternals_Procmon rule as an "indicator", even though that rule identifies a known-good tool. A better design would tag rules as identification or suspicious and only count the suspicious ones.
- An Authenticode signature block being present doesn't mean it's valid. pefile only shows that it's there, so the one-bit-modified copy still reports "signature block: True" even though its signature no longer matches the file. Checking validity needs a tool like osslsigncode or Windows itself, or VirusTotal's signature details.
- I installed triage with pip by mistake, but triage.py is my own script in the same folder as the notebook, imported directly with import triage. The only packages needed are pefile and yara-python.

## 5. Going further
- Procmon.exe vs Procmon64.exe: the three builds have very different section sizes, especially .rsrc.

| Section | Procmon.exe | Procmon64.exe | Procmon64a.exe |
|---|---|---|---|
| .text | 901,632 | 1,028,096 | 1,090,560 |
| .rdata | 239,104 | 326,656 | 354,304 |
| .data | 30,208 | 33,792 | 33,792 |
| .rsrc | 3,021,312 | 796,160 | 783,872 |
| .reloc | 56,832 | 6,144 | 6,144 |
| .pdata | 0 | 36,864 | 27,648 |

  Procmon.exe contains 4 DOS stubs ("This program cannot be run in DOS mode"). Procmon64.exe (2,238,760 bytes) was found byte-for-byte inside it, which explains why its .rsrc is 3 MB. Procmon64a.exe (the ARM64 build) wasn't, so it ships separately. That fits the four PDB paths: Procmon.exe itself, the embedded Procmon64.exe, and the 32-bit and 64-bit builds of its kernel driver, which the PDB paths say exist. So the 32-bit Procmon.exe works as a launcher that carries the 64-bit build in its resources and runs that on 64-bit Windows. The 64-bit builds have a .pdata section (exception-handling tables, which 64-bit Windows requires) and a much smaller .reloc. For triage this matters: an executable hidden in .rsrc is also a classic malware dropper pattern, and here it's benign and signed.
- JSON output and batch processing: triage.py takes any mix of files and folders and writes one JSON report for all of them (triagereport.json), so the results can feed other tools instead of only being read on screen.

## 6. Security analysis
### Strengths
- Combining several weak signals (hash reputation, signature, section names, entropy, imports, strings, YARA) is far more reliable than any single one, and the pipeline never declares a verdict on its own. It lists indicators for an analyst to weigh.
- Hash lookups on VirusTotal reveal reputation without uploading the file, which matters if a sample might contain confidential data.
- The structural YARA rules survived the one-bit change that completely defeated hash matching.

### Limitations
- Static analysis only sees the file on disk. A packed or encrypted sample hides its code, strings and imports, and anything decided at runtime (downloaded payloads, decrypted strings) is invisible.
- The entropy threshold and "few imports" rule can produce false positives (compressed resources, small legitimate tools) and false negatives (packers that pad sections to lower their entropy).
- The pipeline doesn't validate signatures, so a modified file still shows a signature block, and a valid signature from a stolen certificate would also pass.

### What an attacker could still do
- Pack or encrypt the payload so only a stub is visible, then rename UPX's sections to defeat the UPX_Packed rule (the names are trivial to change).
- Resolve every API at runtime, so the import table looks small and harmless, or add junk imports so it looks normal.
- Encrypt strings, so no URLs, IPs or registry keys appear until the program runs.
- Forge the compile timestamp and copy a legitimate program's version information and icon (masquerading). My Sysinternals_Procmon rule only checks strings, so a fake "Process Monitor" would match it.
- Change one byte per victim, so every copy has a unique hash.

### Design principles
- Defence in depth: hash reputation, signatures, structure and behaviour each catch what the others miss.
- Fail-safe defaults: in a real workflow an unknown file with suspicious indicators should go to a sandbox, not be waved through because no single check failed.
- Least privilege and isolation: even static analysis of real malware belongs in an isolated VM, because a slip (double-clicking the sample, a bug in a parser) would otherwise run it on the analyst's machine.

## 7. Reflection
If Procmon were packed, almost every line of my pipeline's output would change. The five standard sections would be replaced by packer sections with entropy near 8, the 539 imports would collapse to a few functions like LoadLibrary and GetProcAddress, the registry keys, domains and version strings would mostly disappear, the entry point would move out of .text, and the Microsoft signature would no longer be valid. The program would behave exactly the same, but it would look like malware. My own results show the opposite trap too: Procmon really does import LoadLibrary, GetProcAddress, VirtualProtect and AdjustTokenPrivileges, and my Dynamic_Api_Resolution rule flagged every build. So no single indicator can be trusted on its own, in either direction. A packed file isn't necessarily malicious, and an unpacked one with normal imports isn't necessarily safe.

In a SOC, a pipeline like this would sit at the start of an investigation, for example when an email attachment or an endpoint alert produces a file. The hashes and imphash go to threat intelligence (VirusTotal, internal blocklists), and the extracted IOCs become SIEM searches to see whether anything else in the organisation touched them. The YARA rules can be deployed to mail gateways and endpoint tools to catch other copies, and the JSON output can feed a ticket or an automated playbook, so analysts only look closely at files that raise real indicators. My results also show why IOC lists need cleaning before they're shared: version numbers posing as IPs and URLs with stray certificate bytes would pollute a blocklist.

The lab uses a benign, signed Microsoft tool so the whole process can be practised without any risk of infection, and so there's a known correct answer to check the method against. That fits the safe-lab rules for reverse engineering: real samples are only handled inside an isolated virtual machine with no network access and a clean snapshot, they're never run on your own computer, and IOCs are defanged before they're shared. Even with a benign file, I kept the binaries out of the repository and only searched VirusTotal by hash.

## References
- Microsoft (2026) Process Monitor (Sysinternals). Available at: https://learn.microsoft.com/sysinternals/downloads/procmon
- Carrera, E. (n.d.) pefile documentation. Available at: https://github.com/erocarrera/pefile
- VirusTotal (n.d.) YARA documentation: writing rules, pe and math modules. Available at: https://yara.readthedocs.io/
- Microsoft (n.d.) PE format. Available at: https://learn.microsoft.com/en-us/windows/win32/debug/pe-format
- Microsoft (n.d.) Communication between user mode and kernel mode (filter manager communication ports). Available at: https://learn.microsoft.com/en-us/windows-hardware/drivers/ifs/communication-between-user-mode-and-kernel-mode
- VirusTotal (n.d.) VirusTotal. Available at: https://www.virustotal.com/
- Sikorski, M. and Honig, A. (2012) Practical Malware Analysis. No Starch Press.
- Shannon, C. E. (1948) 'A Mathematical Theory of Communication', Bell System Technical Journal, 27(3), pp. 379–423.