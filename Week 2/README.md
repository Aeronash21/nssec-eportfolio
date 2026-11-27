# Week 2 – Hybrid Encryption (RSA + AES)

## 1. Aim
The lab builds a small hybrid encryption system: a sender encrypts a message with a fresh AES key, locks that key with the receiver's RSA public key, and sends both over a TCP socket. The receiver uses its private key to recover the AES key and decrypt the message. This is the same idea PGP uses for email, and that TLS uses in a more complete form. Testing it against the CIA triad and the X.800 security services showed which protections the design really gives, and which ones it only appears to give.

## 2. Key concepts
- Hybrid encryption: asymmetric cryptography (RSA) solves key distribution but is slow and can only encrypt small amounts of data. Symmetric cryptography (AES) is fast but needs a shared key. Hybrid encryption uses RSA only to send a one-time AES key, and AES for the actual message.
- Why OAEP matters: textbook RSA (just m^e mod n) is deterministic, so the same message always gives the same ciphertext and an attacker can confirm guesses. It is also malleable: multiplying the ciphertext by 2^e makes it decrypt to 2m without the key. OAEP adds random padding and structure before encrypting, so encrypting the same AES key twice gives different ciphertexts, and changes to the ciphertext make decryption fail instead of producing a related value.
- Why the IV must be fresh, and whether it must be secret: the IV makes each encryption under the same key start from a different point. If a key and IV are reused, the keystream is the same, so XORing two ciphertexts cancels it out and leaves the XOR of the two plaintexts. Knowing one message then reveals the other. The IV doesn't need to be secret: it travels in the clear next to the ciphertext. It just has to be unpredictable and never repeated with the same key.
- Why the receiver loops on recv(): TCP is a byte stream, not a series of messages. One sendall() can arrive as several recv() chunks, and two sends can arrive in one chunk. The lab's receiver keeps reading until recv() returns b"", which means the sender has closed the connection. My improved version sends a 4-byte length first, so the receiver knows exactly how many bytes to read.
- X.800 security services: data confidentiality, data integrity, authentication (data origin and peer entity), non-repudiation and access control. Encryption alone only provides the first of these.
- Security at different layers (lecture): PGP protects the message at the application layer, IPsec protects IP packets at the network layer, and TLS protects sessions above TCP at the transport layer. This lab works at the application layer, like PGP.

## 3. What I did
### Task 1 – Install cryptography and generate keys
- Installed the pyca cryptography library with pip and ran generateKeys.py. It creates a 2048-bit RSA key pair with public exponent 65537 and saves private_key.pem (PKCS8, unencrypted) and public_key.pem.
- Code: generateKeys.py
- Evidence: ![generate_keys.py output and the unencrypted private key](evidence/task1-keys.png)
- What the result shows: the private key file starts with BEGIN PRIVATE KEY, not BEGIN ENCRYPTED PRIVATE KEY, so anyone who can read the file can use the key (improved in Task 7).

### Task 2 – Run receiver.py, then sender.py, in two terminals
- Started receiver.py in one terminal (it binds to localhost:65432 and waits), then ran sender.py in a second terminal.
- Code: receiver.py, sender.py
- Evidence:
  - Receiver and sender: ![receiver and sender terminals](evidence/task2-terminals.png)
- What the result shows: the receiver prints the connecting address and the decrypted message "Hello from the secure sender! This is confidential." Running sender.py first fails with ConnectionRefusedError because nothing is listening yet.

### Task 3 – Toy RSA example
- Worked RSA by hand in Python with p = 61 and q = 53: n = 3233, phi = 3120, e = 17, and d = pow(e, -1, phi) = 2753. Encrypting m = 65 gives c = 2790, which decrypts back to 65.
- I then used the same toy key to show textbook RSA's problems: encrypting "hello" one letter at a time gives the same number for both l's, multiplying the ciphertext by 2^e makes it decrypt to 130 (2 × 65), and trial division factors n straight away, which reveals d.
- Code: week2exercises.ipynb, toy rsa section
- What the result shows: RSA's security comes from n being too large to factor, and textbook RSA leaks patterns and can be manipulated. With a real 2048-bit key and OAEP, encrypting the same AES key twice gives two different 256-byte ciphertexts.

### Task 4 – Annotating the sender and receiver
- Added short comments in my own words to every step of generateKeys.py, sender.py and receiver.py: why AES does the bulk encryption, why the IV is sent in the clear, why OAEP is used, why the receiver loops on recv(), and where the weaknesses are (CFB has no integrity check, pickle.loads runs on network data). I kept the lab's code as given so it's clear which parts are provided.
- Code: generateKeys.py, sender.py, receiver.py

### Task 5 – Capturing the traffic with Wireshark
- Captured on the loopback interface (Loopback: lo0 on macOS) with the display filter tcp.port == 65432, ran the receiver and sender, then used Follow > TCP Stream.
- Evidence:
  - Packet list: ![handshake, data packet and close](evidence/task5-packets.png)
  - Lab version, followed stream: ![pickle payload in hex, no readable text](evidence/task5-stream.png)
  - Improved version, followed stream: ![json field names visible, values encrypted](evidence/task5-secure-stream.png)
- What the result shows: the TCP three-way handshake from the lecture, the data, then the connection closing. None of the message text is readable. What is visible: the pickle header bytes (80 04 95), a 349-byte payload made of the 256-byte RSA-encrypted key, the 16-byte IV and a 51-byte ciphertext. Because CFB doesn't pad, the ciphertext is exactly as long as the 51-character message, so an eavesdropper learns the message length. With the improved version, the JSON field names (version, encryptedKey, nonce, ciphertext) are readable but the values are base64-encoded ciphertext.

### Task 6 – Critique against the CIA triad and X.800
- Went through each CIA property and each X.800 service and checked it against the code and my tests, not the lab's naming (the sender calls itself "secure"). The full critique is in section 6.

### Task 7 – Improved sender and receiver (before/after)
- securekeys.py makes a receiver key pair and a sender signing key pair. Both private keys are encrypted with a passphrase (BestAvailableEncryption), must be at least 15 characters, and are set so only my user can read the files (chmod 600).
- securesender.py signs the message with RSA-PSS, encrypts the signature and message with AES-256-GCM (with the version label and wrapped key as associated data), wraps the AES key with RSA-OAEP, and sends JSON with base64 values behind a 4-byte length prefix. A --tamper flag flips one bit of the ciphertext on the way out, to play the attacker.
- securereceiver.py reads the length, rejects anything over 1 MB, reads exactly that many bytes, then checks the GCM tag and the PSS signature before printing anything.
- Code: securekeys.py, securesender.py, securereceiver.py
- Evidence:
  - Key files: ![lab key unencrypted, new keys encrypted](evidence/task7-keys.png)
  - Normal message: ![tag and signature ok](evidence/task7-normal.png)
  - Tampered message: ![rejected, gcm tag check failed](evidence/task7-tamper.png)
- What the result shows:
  - A normal run prints "tag and signature ok" and the message.
  - With --tamper, the receiver prints "rejected: ciphertext or header was changed (gcm tag check failed)". With the lab's CFB version, the same kind of change goes through silently (section 5).
  - The new private keys start with BEGIN ENCRYPTED PRIVATE KEY, and loading one without the passphrase fails with "Password was not given but private key is encrypted".

## 4. Problems and debugging
- Running the lab code printed a CryptographyDeprecationWarning: "CFB has been moved to cryptography.hazmat.decrepit.ciphers.modes.CFB and will be removed from cryptography.hazmat.primitives.ciphers.modes". The library now treats CFB as legacy, which was another reason to move to AES-GCM.
- sender.py failed with FileNotFoundError: 'public_key.pem' when I ran it before generating the keys, or from a different folder, because the scripts open the .pem files by relative path. The improved scripts build the path from the script's own location (Path(__file__).parent), so they work from any folder.
- Running sender.py before receiver.py gives ConnectionRefusedError. The receiver must be listening first, and it exits after one message, so it has to be restarted before each test.
- *.pem is in my .gitignore, so the keys are never committed. That's correct for private keys, but it means anyone cloning the repo has to run generateKeys.py or securekeys.py first. I added this to the How to run section of the main README.
- In testing, a sender that announced 500 bytes but closed after a few crashed securereceiver.py with an unhandled ConnectionError traceback. I caught it so the receiver rejects the message cleanly instead.
- I also checked the improved receiver against bad input: a declared length of 4,000,000,000 bytes, a pickle payload, a message signed with a different key, and a truncated message. All four are rejected with a clear reason.
- <Add anything you hit yourself, e.g. a port still in use, or Wireshark not showing a loopback interface.>

## 5. Going further
- AES-GCM instead of AES-CFB. Before: with CFB, flipping the bits that turn '1' into '9' in "pay alice 100" made the receiver decrypt "pay alice 900" with no error, even though the attacker never had the key. After: the same change with GCM raises InvalidTag and the message is rejected. The untouched message still decrypts normally.
- RSA-PSS signature for authenticity and non-repudiation. The sender signs the plaintext with its own private key before encrypting (like PGP), and the receiver checks the signature with sender_public.pem. A message encrypted correctly but signed with a different key is rejected, so knowing the receiver's public key is no longer enough to send messages in someone else's name.
- JSON + base64 + a length prefix instead of pickle. Before: a harmless test object made pickle.loads() run a print() call during loading, before any decryption or checks. With os.system in place of print, the same trick would run commands on the receiver. After: json.loads() can only produce plain data, and refuses the same bytes. The length prefix lets the receiver read exactly one message and reject anything over 1 MB. Like Heartbleed in the lecture, the bug class here is trusting a length the other side declares.
- Passphrase-protected private keys. Before: private_key.pem loads with password=None. After: both new private keys are encrypted and need the passphrase. This matches PGP's private key ring, which stores private keys encrypted under a passphrase.
- Timing RSA against AES on 1 MB. AES-GCM encrypted 1 MB in 0.35 ms. RSA-OAEP can only take 190 bytes at a time with a 2048-bit key, so it needed 5,264 calls: 0.06 s to encrypt and 1.86 s to decrypt, roughly 5254 times slower. Its output was also 1,347,584 bytes against AES's 1,000,016. This is why real systems use RSA only for the key.
- Code: week2exercises.ipynb, going further sections, plus the secure scripts

## 6. Security analysis
### CIA triad
- Confidentiality: provided against a passive eavesdropper. Wireshark shows no plaintext, and the AES-256 key is protected by 2048-bit RSA with OAEP. Limitations: the message length, timing, and who is talking to whom all leak. The lab's private key is stored unencrypted. And there's no forward secrecy: if the private key is stolen later, every message captured in the past can be decrypted.
- Integrity: not provided by the lab version. CFB is malleable, so an active attacker can change the message in predictable ways without being detected (the pay alice 900 demo). The improved version gets integrity from the GCM tag, which also covers the version label and wrapped key.
- Availability: weak in the lab version. The receiver handles one connection and exits. It appends data to memory with no size limit, so a sender could exhaust memory just by streaming data. And pickle.loads() lets a malicious payload crash the receiver or take it over. The improved receiver limits messages to 1 MB and rejects malformed input, but still handles only one connection at a time.

### X.800 services
| Service | Lab version | Improved version |
|---|---|---|
| Data confidentiality | Yes (AES-CFB, RSA-OAEP), but length leaks | Yes (AES-GCM), length still leaks |
| Data integrity | No: bit flips go undetected | Yes: GCM tag, tampering rejected |
| Data origin authentication | No: anyone with the public key can send | Yes: RSA-PSS signature checked |
| Non-repudiation | No | Partly: only the sender's key could sign, but nothing proves who owns that key |
| Peer entity authentication | No | No: there's no handshake, and old messages can be replayed |
| Access control | No: anyone who can reach the port can send | No: same open port |

### What an attacker could still do
- Replay a captured message. The receiver accepts it again because there is no timestamp or sequence number. IPsec and TLS both use sequence numbers to stop this.
- Swap the public key files. Keys are just files here, with no certificate authority (TLS) or web of trust (PGP) to prove who they belong to, so an attacker who can replace them can read or forge messages.
- Use the error messages. The receiver says exactly which check failed, which helps an attacker probe it. A real system should return one generic error.
- Forward a signed message. Because the signature covers only the message and not the recipient, a receiver could re-encrypt a signed message to someone else and it would still look like it came from the sender.

### Design principles
- Open design: every algorithm is public, and the security rests only on the keys.
- Fail-safe defaults: the improved receiver rejects anything that doesn't pass every check, and nothing is printed until the tag and signature are verified.
- Least privilege: the private key files are readable only by my user.
- Economy of mechanism: AES-GCM gives encryption and integrity in one well-tested primitive, instead of combining a cipher and a MAC by hand.

## 7. Reflection
The lab's design really provides one security service: confidentiality against someone passively watching the network. When I captured the traffic in Wireshark, none of the message was readable, but the ciphertext was exactly as long as the message, so even that protection leaks something. It only appears to provide integrity and authentication. The receiver prints "Decrypted message" whether or not the ciphertext was changed, and anyone with the public key can send to it. The pay alice 900 demo made this concrete for me: I hadn't expected an attacker to be able to change a specific number without ever knowing the key. The design is close to PGP: a one-time session key wrapped with the recipient's public key, even using the same CFB mode. Testing the improved version also showed me how fiddly key management is. I re-ran securekeys.py partway through, which replaced every key and passphrase, so my sender passphrase stopped working, and a receiver started before the change would have rejected new messages. In a real system this is key rotation, and it's why PGP and TLS rely on whole infrastructures for distributing and replacing keys. If I deployed this for real, the first thing I would change is not to build my own protocol at all, but to run the connection over TLS 1.3 using Python's ssl module, because it already solves replay, key authentication and forward secrecy, which my version still doesn't.

## References
- ITU-T (1991) X.800: Security architecture for Open Systems Interconnection for CCITT applications.
- Stallings, W. Network Security Essentials. Prentice Hall (module reading list), chapters on PGP, IPsec and TLS.
- pyca/cryptography (n.d.) Cryptography documentation: RSA, AES-GCM (AEAD) and key serialisation. Available at: https://cryptography.io/en/latest/
- Dworkin, M. (2007) NIST SP 800-38D: Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC. NIST.
- Moriarty, K. et al. (2016) RFC 8017: PKCS #1: RSA Cryptography Specifications Version 2.2 (OAEP and PSS). IETF.
- Rescorla, E. (2018) RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3. IETF.
- Python Software Foundation (n.d.) pickle – Python object serialisation (security warning). Available at: https://docs.python.org/3/library/pickle.html
- Real Python (n.d.) Socket programming in Python. Available at: https://realpython.com/python-sockets/
