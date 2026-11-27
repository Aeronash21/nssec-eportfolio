# sender.py
# client side: encrypts the message with a fresh aes key, locks that key with rsa, sends both
import socket
import os
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import pickle


# receiver's public key, anyone can have this
with open("public_key.pem", "rb") as f:
    public_key = serialization.load_pem_public_key(f.read())


# the secret
message = b"Hello from the secure sender! This is confidential."


# 1. new random aes key and iv for every message
# os.urandom uses the os's secure random generator
aes_key = os.urandom(32)  # AES-256
iv = os.urandom(16)  # must be fresh each time, doesn't need to be secret


# 2. aes does the bulk encryption because it's fast
# cfb works like a stream cipher, so ciphertext is the same length as the message
cipher = Cipher(algorithms.AES(aes_key), modes.CFB(iv))
encryptor = cipher.encryptor()
encrypted_message = encryptor.update(message) + encryptor.finalize()


# 3. rsa only encrypts the 32-byte aes key, oaep adds randomness and structure
encrypted_key = public_key.encrypt(
    aes_key,
    padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None
    )
)


# 4. bundle the 3 parts into bytes, the iv travels in the clear
payload = pickle.dumps((encrypted_key, iv, encrypted_message))


# 5. connect, send everything, closing the socket tells the receiver we're done
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect(("localhost", 65432))
    s.sendall(payload)  # keeps sending until every byte is out
    print("✅ Encrypted message sent!")