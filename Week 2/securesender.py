# securesender.py
# improved sender: aes-gcm, rsa-oaep key wrap, rsa-pss signature, json framing
# run securereceiver.py first, add --tamper to flip one bit on the way out
import base64
import json
import os
import socket
import struct
import sys
from getpass import getpass
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

keyDir = Path(__file__).parent
host, port = 'localhost', 65432
version = b'nssec-w2-v1'  # protocol label, gcm authenticates it too


def toB64(data):
    return base64.b64encode(data).decode('ascii')


# receiver's public key wraps the aes key, my private key signs
receiverPublic = serialization.load_pem_public_key((keyDir / 'receiver_public.pem').read_bytes())
try:
    senderPrivate = serialization.load_pem_private_key(
        (keyDir / 'sender_private.pem').read_bytes(),
        password=getpass('sender key passphrase: ').encode(),
    )
except ValueError:
    sys.exit('wrong passphrase for sender_private.pem')

message = input('message to send: ').encode()

# 1. sign the plaintext first, like pgp, pss is randomised like oaep
signature = senderPrivate.sign(
    message,
    padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
    hashes.SHA256(),
)

# 2. fresh aes key and nonce every message, 12 bytes is the normal gcm nonce
aesKey = AESGCM.generate_key(bit_length=256)
nonce = os.urandom(12)

# 3. wrap the aes key with rsa-oaep, same as the lab
encryptedKey = receiverPublic.encrypt(
    aesKey,
    padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
)

# 4. gcm encrypts signature + message and adds a 16-byte tag
# version + wrapped key go in as associated data, so swapping them is caught too
ciphertext = AESGCM(aesKey).encrypt(nonce, signature + message, version + encryptedKey)

if '--tamper' in sys.argv:
    ciphertext = bytearray(ciphertext)
    ciphertext[-20] ^= 0x01  # play the attacker, flip one bit
    ciphertext = bytes(ciphertext)
    print('tamper mode: flipped one bit of the ciphertext')

# 5. json + base64 instead of pickle, json can only ever hold data
payload = json.dumps({
    'version': version.decode(),
    'encryptedKey': toB64(encryptedKey),
    'nonce': toB64(nonce),
    'ciphertext': toB64(ciphertext),
}).encode()

# 6. 4-byte length prefix so the receiver knows exactly how much to read
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect((host, port))
    s.sendall(struct.pack('>I', len(payload)) + payload)

print('signed, encrypted message sent:', len(payload), 'bytes')