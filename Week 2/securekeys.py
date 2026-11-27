# securekeys.py
# makes 2 rsa key pairs, both private keys locked with a passphrase
# receiver pair: unwraps the aes key, sender pair: signs messages
import os
from getpass import getpass
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

keyDir = Path(__file__).parent  # keys sit next to the scripts, works from any folder


# ask twice so a typo doesn't lock out
def askPassphrase(owner):
    while True:
        first = getpass(f'passphrase for the {owner} private key: ')
        second = getpass('type it again: ')
        if first != second:
            print("they don't match, try again")
        elif len(first) < 15:
            print('use at least 15 characters, a few random words works well')
        else:
            return first.encode()


def makeKeyPair(owner):
    passphrase = askPassphrase(owner)
    privateKey = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    # private key encrypted with the passphrase instead of NoEncryption()
    privatePath = keyDir / f'{owner}_private.pem'
    privatePath.write_bytes(privateKey.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(passphrase),
    ))
    os.chmod(privatePath, 0o600)  # only my user can read it

    publicPath = keyDir / f'{owner}_public.pem'
    publicPath.write_bytes(privateKey.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ))
    print(f'saved {privatePath.name} (encrypted) and {publicPath.name}')


makeKeyPair('receiver')
makeKeyPair('sender')