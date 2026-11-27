# generate_keys.py
# makes the receiver's rsa key pair, run once before anything else
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


# 2048-bit rsa key, 65537 is the standard public exponent
private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)


# save the private key, no password so anyone who gets the file can use it
with open("private_key.pem", "wb") as f:
    f.write(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
    )


# the public key comes from the private one, can be shared
public_key = private_key.public_key()
with open("public_key.pem", "wb") as f:
    f.write(
        public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )


print("✅ Keys saved: private_key.pem, public_key.pem")