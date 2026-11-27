# receiver.py
# server side: waits for one connection, unwraps the aes key with rsa, then decrypts the message
import socket
import pickle
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


# only the receiver has this key, it's what makes the aes key recoverable
with open("private_key.pem", "rb") as f:
    private_key = serialization.load_pem_private_key(f.read(), password=None)


# tcp server on this machine only, port 65432
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind(("localhost", 65432))
    s.listen()
    print("Waiting for connection...")
    conn, addr = s.accept()  # blocks until the sender connects
    with conn:
        print(f"Connected by {addr}")
        data = b""
        # tcp is a stream, one recv() can return part of the data,
        # so keep reading until the sender closes (recv returns b"")
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            data += chunk


# split the payload back into its 3 parts
# pickle.loads on network data can run code an attacker sends
encrypted_key, iv, encrypted_message = pickle.loads(data)


# 1. rsa-oaep decrypt to get the one-time aes key back
aes_key = private_key.decrypt(
    encrypted_key,
    padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None
    )
)
# 2. aes-cfb decrypt with the same key and iv the sender used
# cfb has no integrity check, changed ciphertext just decrypts to changed text
cipher = Cipher(algorithms.AES(aes_key), modes.CFB(iv))
decryptor = cipher.decryptor()
message = decryptor.update(encrypted_message) + decryptor.finalize()


print("Decrypted message:", message.decode())