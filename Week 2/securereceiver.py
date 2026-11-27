# securereceiver.py
# improved receiver: length-prefixed json, aes-gcm tag check, rsa-pss signature check
import base64
import binascii
import json
import socket
import struct
import sys
from getpass import getpass
from pathlib import Path

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

keyDir = Path(__file__).parent
host, port = 'localhost', 65432
version = b'nssec-w2-v1'
maxPayload = 1_000_000  # don't trust the sender's length blindly


# tcp is a stream, keep reading until exactly size bytes
def recvExact(conn, size):
    data = b''
    while len(data) < size:
        chunk = conn.recv(min(4096, size - len(data)))
        if not chunk:
            raise ConnectionError('connection closed before the full message arrived')
        data += chunk
    return data


def fromB64(text):
    return base64.b64decode(text, validate=True)


# my private key unwraps the aes key, the sender's public key checks the signature
try:
    receiverPrivate = serialization.load_pem_private_key(
        (keyDir / 'receiver_private.pem').read_bytes(),
        password=getpass('receiver key passphrase: ').encode(),
    )
except ValueError:
    sys.exit('wrong passphrase for receiver_private.pem')
senderPublic = serialization.load_pem_public_key((keyDir / 'sender_public.pem').read_bytes())
sigLength = senderPublic.key_size // 8  # 256 bytes for a 2048-bit key

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind((host, port))
    s.listen()
    print('waiting for connection...')
    conn, addr = s.accept()
    with conn:
        print('connected by', addr)
        # read the 4-byte length, check it, then read exactly that many bytes
        try:
            (size,) = struct.unpack('>I', recvExact(conn, 4))
            if size > maxPayload:
                sys.exit(f'rejected: declared size {size} is over the {maxPayload} byte limit')
            payload = recvExact(conn, size)
        except ConnectionError as err:
            sys.exit(f'rejected: {err}')

try:
    fields = json.loads(payload)  # only ever gives back plain data, never runs code
    if not isinstance(fields, dict) or fields.get('version') != version.decode():
        raise ValueError('unknown message format')
    encryptedKey = fromB64(fields['encryptedKey'])
    nonce = fromB64(fields['nonce'])
    ciphertext = fromB64(fields['ciphertext'])

    # 1. unwrap the aes key
    aesKey = receiverPrivate.decrypt(
        encryptedKey,
        padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
    )

    # 2. gcm checks the tag before giving anything back
    plaintext = AESGCM(aesKey).decrypt(nonce, ciphertext, version + encryptedKey)

    # 3. split off the signature and check it against the sender's public key
    signature, message = plaintext[:sigLength], plaintext[sigLength:]
    senderPublic.verify(
        signature,
        message,
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
        hashes.SHA256(),
    )
    text = message.decode()
except InvalidTag:
    sys.exit('rejected: ciphertext or header was changed (gcm tag check failed)')
except InvalidSignature:
    sys.exit("rejected: signature doesn't match the sender's public key")
except (ValueError, KeyError, binascii.Error) as err:
    sys.exit(f'rejected: malformed message ({err})')

print('tag and signature ok: unchanged and signed by the sender')
print('decrypted message:', text)
