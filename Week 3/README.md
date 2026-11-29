# Week 3 – Authentication: Passwords, Hashing and 2FA

## 1. Aim
The lab works through how a login system should treat passwords: judging how strong they are, never storing them in plaintext, hashing them with a slow salted algorithm, adding a secret pepper, and adding a second factor with time-based one-time passwords (TOTP). Testing my own password meter against real breach data, and timing fast hashes against bcrypt, showed where common password advice helps and where it is misleading.

## 2. Key concepts
- Authentication vs authorisation (lecture): authentication checks you are who you say you are; authorisation checks you are allowed to do what you're trying to do. Registration, login and recovery all have to be secure, because the weakest of the three decides how secure the system is.
- Why length matters more than complexity: the entropy estimate is H = L × log2(N), where L is the length and N is the size of the character pool. Each extra character adds a full log2(N) bits, but widening the pool from 26 lowercase letters to all 94 printable symbols only adds log2(94/26) ≈ 1.85 bits per character. So 8 characters from all 94 symbols give 52.4 bits, while 12 lowercase letters give 56.4 and 16 give 75.2. Complexity rules also push people into predictable patterns (P@ssw0rd), which the formula doesn't see.
- Hashing vs encryption: a hash is one-way, so a stolen password database can't simply be decrypted. MD5 and SHA-256 are designed to be fast, which is good for checking files but bad for passwords, because an attacker can test millions of guesses per second on one CPU core and far more on a GPU.
- What bcrypt's cost factor controls: bcrypt repeats its expensive key setup 2^cost times, so cost 12 means 4,096 rounds and each +1 doubles the time, for the defender and the attacker alike. The cost is stored inside the hash, so old hashes still verify when it's raised, and they can be re-hashed at the user's next login. It should be chosen by benchmarking on the real server: the highest cost that keeps a login acceptable (around 250 ms), never below OWASP's minimum of 10, and revisited as hardware gets faster.
- Why a salt defeats rainbow tables but not a targeted guess: a rainbow table is worked out once and reused against any unsalted database. A unique random salt per user means identical passwords get different hashes, and the attacker would need a separate table for every salt, so precomputation is pointless. But the salt is stored right next to the hash, so an attacker going after one account just hashes each guess with that account's salt. That's an ordinary dictionary attack, which is why the hash still needs to be slow.
- Pepper: one secret shared by all passwords and stored outside the database (an environment variable here; a vault or HSM in a real system). If only the database is stolen, the attacker can't check any guess at all.
- TOTP: the server and the authenticator app share a secret, and both turn the current 30-second time window into a 6-digit code with HMAC. It's "something you have" on top of "something you know", and it avoids SMS codes, which can be intercepted or stolen by SIM swapping.
- The convenience vs security paradox (lecture): the most secure options tend to be the least convenient, and if authentication is too painful, users find shortcuts that undo it.

## 3. What I did
### Task 1 – Build the password meter
- passwordMeter() gives a point each for reaching 8 and 12 characters, and a point each for uppercase, lowercase, digits and symbols (string.punctuation), for a score out of 6. A password on the common list scores 0 whatever else it has. It returns the score, a rating (weak 0–2, medium 3–4, strong 5–6), an entropy estimate from entropyBits() using math.log2, and a feedback message for each rule the password misses.
- Code: week3exercises.ipynb, section 1
- Evidence: ![password meter output for Pass123 and MyP@ssw0rd](evidence/task1-meter.png)
- What the result shows: Pass123 scores 3/6 (medium, 41.7 bits) because it is only 7 characters and has no symbol. MyP@ssw0rd scores 5/6 (strong, 65.5 bits) because it is longer and uses all four character types. By the meter's rules the second is much better, but the breach data in section 5 shows why that's misleading.

### Task 2 – Test it on a range of passwords
- Ran the meter on Pass123, MyP@ssw0rd, CorrectHorseBatteryStaple, asdfghjkl, password, a 20-character random string made with the secrets module, and my own passphrase, "dark token moves slowly". I then checked the entropy figures by hand and compared length against complexity directly.
- Code: week3exercises.ipynb, section 2
- Evidence: ![results table for the test passwords](evidence/task2-results-table.png)
- What the result shows:

| Password | Length | Score | Rating | Entropy (bits) |
|---|---|---|---|---|
| Pass123 | 7 | 3/6 | medium | 41.7 |
| MyP@ssw0rd | 10 | 5/6 | strong | 65.5 |
| CorrectHorseBatteryStaple | 25 | 4/6 | medium | 142.5 |
| asdfghjkl | 9 | 2/6 | weak | 42.3 |
| password | 8 | 0/6 | weak (common) | 37.6 |
| random string (qJCTE(J@M/r"0mU]q[Q[) | 20 | 6/6 | strong | 131.1 |
| dark token moves slowly | 23 | 3/6 | medium | 109.4 |

  The hand calculations match: 7 × log2(62) = 41.7, 10 × log2(94) = 65.5, 25 × log2(52) = 142.5 and 9 × log2(26) = 42.3. The meter and the formula already disagree: CorrectHorseBatteryStaple has the highest entropy in the table but only rates medium, my 23-character passphrase gets 109.4 bits but also only rates medium, and asdfghjkl is a keyboard pattern the formula treats as 42 random bits.

### Task 3 – Compare MD5, SHA-256 and bcrypt
- Hashed the same password with hashlib.md5, hashlib.sha256 and bcrypt.hashpw (default cost 12). A single MD5 hash is too fast to time reliably in one call, so I timed MD5 and SHA-256 over 100,000 runs and bcrypt over 3, using time.perf_counter(). From that I worked out guesses per second and how long a 14-million-word list (about the size of the RockYou leak) would take on one CPU core.
- Code: week3exercises.ipynb, section 3
- Evidence: ![md5, sha-256 and bcrypt outputs side by side with timings](evidence/task3-hash-comparison.png)
- What the result shows:

| Algorithm | Output length | Time per hash | Guesses/sec (1 core) | 14 million guesses |
|---|---|---|---|---|
| MD5 | 32 hex characters | 0.0003 ms | 3,333,852 | 4.20 s |
| SHA-256 | 64 hex characters | 0.0003 ms | 3,582,464 | 3.91 s |
| bcrypt (cost 12) | 60 characters | 170.5 ms | 6 | 27.6 days |

  bcrypt is over half a million times slower than MD5 per guess, which turns a word list that takes 4 seconds into nearly a month on one core. bcrypt.checkpw() accepts the right password and rejects one with a single extra character.

### Task 4 – Label the parts of a bcrypt hash
- Hashed MyP@ssw0rd twice and split each 60-character result into its parts with bcryptParts().
- Code: week3exercises.ipynb, section 4
- Evidence: ![two bcrypt hashes of the same password split into parts](evidence/task4-bcrypt-parts.png)
- What the result shows:

| | Version | Cost | Salt (22 characters) | Hash (31 characters) |
|---|---|---|---|---|
| first | 2b | 12 | lr9nwBSP.REMPclbWayV.O | GUDpGogFvG4ttCVJh86ACB.jtDMjb1O |
| second | 2b | 12 | fRs8dntsaKoLNlaYFoC8e. | XbSyPzEDpSynm1Rgxbr1TmK4mN40YlW |

  The two outputs differ because gensalt() made a new random salt each time, which changes the whole hash. Yet checkpw() returned True for both, because it reads the version, cost and salt back out of the stored hash and repeats the calculation with the attempted password.

### Task 5 – No salt, salt, then salt + pepper
- Hashed user123password with plain SHA-256 twice, then with two different os.urandom(16) salts, then with a salt plus a pepper. The pepper is read from the PEPPER environment variable, or typed in with getpass if that isn't set, so it never appears in my code or the saved notebook.
- Code: week3exercises.ipynb, section 5
- Evidence: ![no salt, salt and salt + pepper output](evidence/task5-salt-pepper.png)
- What the result shows: without a salt both hashes are identical (6384e02d…), so anyone with a table of common-password hashes, or two users sharing a password, is exposed straight away. With salts the two hashes are completely different (7973c919… and 539d29fd…). With the pepper, an attacker who has the salt and hash and even guesses the right password still can't confirm it: the check without the pepper returned False, and only the check with the pepper returned True.

### Task 6 – Discussion: what can an attacker with the database do?
- Simulated all three cases with a small precomputed lookup table, standing in for a rainbow table, and a targeted dictionary attack.
- Code: week3exercises.ipynb, section 5 (discussion)
- Evidence: ![attacker view of unsalted, salted and peppered records](evidence/task6-discussion.png)
- What the result shows:
  - SHA-256 only: one table lookup recovered user123password. Every common password in the database falls the same way, and identical hashes show which users share a password.
  - With a salt per user: the table lookup found nothing, but a targeted attack that hashes each guess with that account's stored salt still found user123password. The attacker has to work account by account, but with a fast hash each account is still cheap.
  - With salt and pepper: the same targeted attack found nothing. Offline cracking can't begin until the attacker also steals the pepper, which lives somewhere other than the database. If the application server itself is compromised, the pepper goes too and we're back to the salted case.

### Task 7 – The rest of the lab sheet: 2FA, dictionary attack and the complete system
- TOTP: generated a secret with pyotp and saved the provisioning URI as a QR code for an authenticator app. I print only a masked version of the secret (ZIZ6****…), because a printed secret would be saved in the notebook and pushed to GitHub.
- Dictionary attack: hashed "password" with MD5 and SHA-256 and found it from a 10-word list in 0.005 ms and 0.004 ms. The same 10 guesses against a bcrypt hash took 1,868 ms, about 187 ms per guess.
- AuthSystem: registerUser() rejects passwords the meter doesn't rate strong, stores a bcrypt hash and a TOTP secret, and authenticate() needs the password and a current code. Every failure gives the same "login failed" message, and an unknown username still triggers a bcrypt check against a dummy hash, so neither the message nor the timing reveals which usernames exist.
- Code: week3exercises.ipynb, sections 6 to 8
- Evidence:
  - TOTP codes: ![totp codes changing every 30 seconds and the verify check](evidence/task7-totp.png)
  - Complete system: ![auth system test results](evidence/task7-auth-system.png)
- What the result shows:
  - TOTP: the notebook showed a new code in each 30-second window (780644 at 21:41:16, 543694 at 21:41:31, 522196 at 21:42:01; the first gap is shorter because it started partway through a window). The code I typed in was rejected, and so was a code from two minutes earlier (see section 4).
  - Complete system: Pass123 was rejected at registration. The strong password registered, and login failed with a wrong password, a wrong code and an unknown username, and only succeeded with everything right.
  - It also exposes the meter's blind spot: the 26-character passphrase "orange kettle sings loudly" was rejected as too weak, while MyP@ssw0rd, which appears in 26,614 breaches, was accepted.

## 4. Problems and debugging
- A space isn't in string.punctuation, so without special handling a passphrase's spaces wouldn't count towards the character pool at all. I add one extra symbol to the pool when a password contains a space, which is why "dark token moves slowly" uses a pool of 27.
- A single MD5 hash takes well under a microsecond, too short to time reliably in one call with time.perf_counter(), so I averaged over 100,000 runs (3 for bcrypt, which is slow enough to time directly).
- The TOTP code I typed was rejected. Each run of the QR cell makes a brand new secret and overwrites totp_qr.png, so an authenticator app that scanned a QR code from an earlier run produces codes for a secret the notebook no longer uses. A code also stops working once its 30-second window passes, because verify() only accepts the current window by default. The fix is to delete the old entry in the app, scan the newest totp_qr.png, and run the check cell straight away. valid_window=1 would accept one window either side, at a small security cost.
- The Have I Been Pwned cell printed a NotOpenSSLWarning: urllib3 v2 only supports OpenSSL 1.1.1+, but my Python is the macOS Command Line Tools Python 3.9, which is built with LibreSSL 2.8.3. The requests still worked, but the long-term fix is a newer Python (from python.org or Homebrew) built against OpenSSL.
- bcrypt only uses the first 72 bytes of a password. Older versions of the library silently cut longer passwords, but the version I installed raises a ValueError ("password cannot be longer than 72 bytes"), which my Argon2id cell catches.
- Setting PEPPER with export in a different terminal doesn't reach a Jupyter kernel that's already running. The variable has to be set before Jupyter starts, so the notebook falls back to asking for it with getpass.
- totp_qr.png contains the TOTP secret, so I added it to .gitignore and left it out of every screenshot.

## 5. Going further
- Benchmarking bcrypt cost 10 to 14: one hash took 43, 84, 180, 345 and 700 ms, roughly doubling at each step as expected. The highest cost under a 250 ms login budget on my machine was 12 (180 ms). Cost 13 would make every guess twice as expensive for an attacker, but at 345 ms it would also make every login noticeably slower, so I'd choose 12 for a real login on similar hardware. It's above OWASP's minimum of 10, a production server would need its own benchmark, and the cost should go up as hardware improves.
  - Evidence: ![bcrypt time against cost factor](evidence/cost-chart.png)
- Have I Been Pwned range API: pwnedCount() SHA-1 hashes the password locally and sends only the first 5 hex characters. For MyP@ssw0rd the full hash 02E2ECFA5E193F442711E5825DA71C09FA7A778B stayed on my machine and only 02E2E was sent. The API sent back 2,158 suffixes (padding was on, which adds dummy entries so the response size doesn't give anything away), and the match happened locally. The service can't tell which of the passwords in that range I was checking, which is the k-anonymity property.
  - Evidence: ![meter rating next to breach count](evidence/hibp-table.png)

| Password | Meter rating | Seen in breaches |
|---|---|---|
| password | weak (0/6) | 52,373,976 |
| asdfghjkl | weak (2/6) | 4,534,960 |
| Pass123 | medium (3/6) | 147,300 |
| MyP@ssw0rd | strong (5/6) | 26,614 |
| CorrectHorseBatteryStaple | medium (4/6) | 150 |
| random string | strong (6/6) | 0 |
| dark token moves slowly | medium (3/6) | 0 |

- NIST-style check: nistCheck() follows SP 800-63B-4. It requires at least 8 characters (allowed because this system also uses TOTP; 15 if the password were the only factor), rejects anything that appears in a breach, and has no composition rules. It accepted "orange kettle sings loudly", rejected MyP@ssw0rd as breached and rejected Pass123 as too short, the opposite of my meter on the first two. My own passphrase would pass too (23 characters, 0 breaches).
- Argon2id vs bcrypt: argon2-cffi's default settings (m=65536, t=3, p=4 in the hash string, meaning 64 MiB of memory, 3 passes and 4 lanes) took 30 ms. OWASP's minimum settings (19 MiB, 2 passes, 1 lane) took 17 ms, against 180 ms for bcrypt cost 12. Argon2id is faster here, but each guess needs 64 MiB of memory, so an attacker can't run thousands of guesses in parallel on a GPU without that much memory for each one. For a real login I'd raise its time cost until it reached the same ~250 ms budget. It also has no 72-byte limit: it verified a 100-character password that bcrypt refused.
  - Evidence: ![argon2id and bcrypt timings and hashes](evidence/argon2.png)

## 6. Security analysis
### CIA triad
- Confidentiality: slow salted hashing means a stolen database doesn't directly reveal passwords, and the pepper adds a second secret kept elsewhere. Limitations: the mock database stores TOTP secrets in plaintext, so anyone who steals it can generate valid codes. They should be encrypted, with the key kept apart like the pepper.
- Integrity: the password and TOTP together make it much harder for someone else to log in as a user, which protects everything the account can change.
- Availability: bcrypt's cost is also a denial-of-service lever. Each login costs about 180 ms of CPU on my machine, so a flood of login attempts can tie up a server. Locking accounts after failed attempts would stop guessing, but lets an attacker lock real users out. Rate limiting is the usual compromise.

### Where the meter disagrees with real strength
- It rewards composition, not unpredictability. MyP@ssw0rd rates strong but appears in 26,614 breaches, CorrectHorseBatteryStaple rates medium despite 142.5 bits by the formula and has still been seen 150 times, and asdfghjkl (4,534,960 breaches) scores as if it were random.
- The entropy formula assumes every character was chosen at random. Real passwords are words, names, dates and keyboard patterns, so the formula overestimates them.
- NIST SP 800-63B-4 says verifiers shall not impose composition rules, and asks for length (15+ for single-factor, 8+ with MFA) plus screening against breached passwords. My meter does the opposite: 4 of its 6 points are for composition, it stops rewarding length at 12, and its common-password check is a 10-word list.

### What an attacker could still do
- Guess online: AuthSystem has no rate limiting or lockout, and a 6-digit TOTP has only 1,000,000 values, so an attacker who already has the password could keep trying codes.
- Phish in real time: a fake login page can relay a TOTP code to the real site within its 30 seconds. Phishing-resistant options like FIDO2 keys and passkeys are where the lecture says the industry is heading.
- Use the recovery route: there's no password reset flow here. The lecture points out that weak recovery can bypass strong authentication, so that's where a real version would need the most care.
- Enumerate usernames at registration: registerUser() says "username taken". authenticate() avoids leaking usernames, but registration still does, which is a common usability trade-off.
- Steal the pepper: if the app server is compromised, an environment variable is readable, and changing the pepper means every user has to reset their password (lecture).

### Design principles
- Defence in depth: slow hashing, a salt, a pepper and a second factor each cover a different failure.
- Fail-safe defaults: authentication only succeeds when every check passes, and every failure looks the same.
- Separation of secrets: the pepper and TOTP key material belong outside the database they protect.
- Psychological acceptability: the convenience paradox. A meter that rejects long passphrases pushes users towards short, symbol-stuffed passwords that attackers already have.

## 7. Reflection
My meter disagrees most with real strength on MyP@ssw0rd and on my own passphrase. It rates MyP@ssw0rd strong because it ticks every character box, but Have I Been Pwned shows it in 26,614 breaches, so an attacker would try it early. Meanwhile "dark token moves slowly" only rates medium even though it is 23 characters long and has never appeared in a breach, and my complete system turned away a 26-character passphrase as too weak. What surprised me most was that the meter and the entropy formula both looked scientific but measured the wrong thing: whether a password looks complicated, not whether an attacker would guess it.

I saw the convenience vs security paradox in several places. bcrypt's cost is a direct trade: cost 13 would double an attacker's work, but at 345 ms it would also slow every honest login, so I chose cost 12 at 180 ms. TOTP adds a step to every login, and my first typed code was rejected, which showed how unforgiving a 30-second window and a fresh secret can be. Strict composition rules are meant to make passwords safer, but they make them harder to remember, which pushes people towards reuse and predictable substitutions like the ones in MyP@ssw0rd.

NIST SP 800-63B-4 favours length and breach screening over composition rules, and my meter doesn't agree with it: most of its points are for character types. My nistCheck() function made the opposite decisions on the same passwords, accepting the long passphrase and rejecting the breached one, and I think those decisions were better. If I were building a real system, I would drop the composition points, screen every new password against Have I Been Pwned, use Argon2id tuned to a 250 ms budget, and add rate limiting on logins before anything else.

## References
- NIST (2025) SP 800-63B-4: Digital Identity Guidelines – Authentication and Authenticator Management. Available at: https://pages.nist.gov/800-63-4/sp800-63b.html
- OWASP (n.d.) Password Storage Cheat Sheet. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- Provos, N. and Mazières, D. (1999) 'A Future-Adaptable Password Scheme', Proceedings of the USENIX Annual Technical Conference (bcrypt).
- Biryukov, A., Dinu, D., Khovratovich, D. and Josefsson, S. (2021) RFC 9106: Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications. IETF.
- M'Raihi, D. et al. (2011) RFC 6238: TOTP: Time-Based One-Time Password Algorithm. IETF.
- Hunt, T. (n.d.) Pwned Passwords and the range API (k-anonymity). Available at: https://haveibeenpwned.com/Passwords
- pyca/bcrypt (n.d.) bcrypt documentation and changelog. Available at: https://github.com/pyca/bcrypt
- PyOTP (n.d.) PyOTP documentation. Available at: https://pyauth.github.io/pyotp/
- urllib3 (n.d.) Issue 3020: urllib3 v2 and LibreSSL. Available at: https://github.com/urllib3/urllib3/issues/3020
