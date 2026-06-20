import pytest
from datetime import datetime, timedelta, timezone
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    Cipher,
)
from app.core.exceptions import UnauthorizedError

SECRET = "super-secret-key-at-least-32-characters-largo"
VALID_KEY = "abcdefghijklmnopqrstuvwxyz012345"


class TestArgon2Hashing:
    def test_hash_and_verify_round_trip(self):
        password = "my-secure-password-123!"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed) is True

    def test_different_salts_for_same_password(self):
        pwd = "same-password"
        h1 = hash_password(pwd)
        h2 = hash_password(pwd)
        assert h1 != h2

    def test_wrong_password_fails(self):
        hashed = hash_password("correct-password")
        assert verify_password("wrong-password", hashed) is False

    def test_empty_password(self):
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("x", hashed) is False

    def test_unicode_password(self):
        pwd = "ñññáéíóú😀"
        hashed = hash_password(pwd)
        assert verify_password(pwd, hashed) is True


class TestJWTAccessToken:
    def test_create_and_decode(self):
        data = {"sub": "user-id-123", "tenant_id": "tenant-id-456", "roles": []}
        token = create_access_token(data, SECRET, expires_minutes=15)
        assert isinstance(token, str)
        assert len(token) > 20

        payload = decode_token(token, SECRET)
        assert payload["sub"] == "user-id-123"
        assert payload["tenant_id"] == "tenant-id-456"
        assert payload["type"] == "access"
        assert payload["roles"] == []
        assert "exp" in payload
        assert "iat" in payload

    def test_expired_token_raises(self):
        from datetime import timedelta
        token = create_access_token(
            {"sub": "u1"}, SECRET, expires_minutes=-1
        )
        with pytest.raises(UnauthorizedError):
            decode_token(token, SECRET)

    def test_invalid_signature_raises(self):
        token = create_access_token({"sub": "u1"}, SECRET)
        with pytest.raises(UnauthorizedError):
            decode_token(token, "different-secret-key-at-least-32-char")

    def test_tampered_token_raises(self):
        token = create_access_token({"sub": "u1"}, SECRET)
        parts = token.split(".")
        parts[1] = "eyJzdWIiOiJ1MiJ9"
        tampered = ".".join(parts)
        with pytest.raises(UnauthorizedError):
            decode_token(tampered, SECRET)


class TestJWTRefreshToken:
    def test_create_and_decode(self):
        data = {"sub": "user-id", "tenant_id": "tid"}
        token = create_refresh_token(data, SECRET, expires_minutes=1440)
        payload = decode_token(token, SECRET)
        assert payload["type"] == "refresh"
        assert payload["sub"] == "user-id"


class TestCipherStillWorks:
    def test_cipher_round_trip(self):
        cipher = Cipher(VALID_KEY)
        assert cipher.decrypt(cipher.encrypt("test-data")) == "test-data"
