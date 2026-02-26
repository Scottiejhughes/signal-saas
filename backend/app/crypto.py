from cryptography.fernet import Fernet
from .config import FERNET_KEY

def fernet():
    if not FERNET_KEY:
        raise RuntimeError("Missing FERNET_KEY")
    return Fernet(FERNET_KEY.encode())

def encrypt(s: str) -> str:
    return fernet().encrypt(s.encode()).decode()

def decrypt(s: str) -> str:
    return fernet().decrypt(s.encode()).decode()
