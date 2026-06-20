import base64
from datetime import datetime, timedelta, timezone
from typing import Any

from argon2 import PasswordHasher
from cryptography.fernet import Fernet
from jose import JWTError, jwt

from app.core.exceptions import UnauthorizedError

_ph = PasswordHasher()
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, hash: str) -> bool:
    try:
        return _ph.verify(hash, password)
    except Exception:
        return False


def create_access_token(
    data: dict[str, Any],
    secret: str,
    expires_minutes: int = 15,
    token_type: str = "access",
) -> str:
    to_encode = data.copy()
    to_encode.update(
        {
            "exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes),
            "iat": datetime.now(timezone.utc),
            "type": token_type,
        }
    )
    return jwt.encode(to_encode, secret, algorithm=ALGORITHM)


def create_refresh_token(
    data: dict[str, Any], secret: str, expires_minutes: int = 1440
) -> str:
    to_encode = data.copy()
    to_encode.update(
        {
            "exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes),
            "iat": datetime.now(timezone.utc),
            "type": "refresh",
        }
    )
    return jwt.encode(to_encode, secret, algorithm=ALGORITHM)


def decode_token(token: str, secret: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, secret, algorithms=[ALGORITHM])
    except JWTError:
        raise UnauthorizedError("Invalid token")


class Cipher:
    def __init__(self, key: str):
        raw = key.encode().ljust(32)[:32]
        fernet_key = base64.urlsafe_b64encode(raw)
        self._fernet = Fernet(fernet_key)

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        return self._fernet.decrypt(ciphertext.encode()).decode()

