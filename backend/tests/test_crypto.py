import pytest
from cryptography.fernet import InvalidToken

from app.core.security import Cipher

VALID_KEY = "abcdefghijklmnopqrstuvwxyz012345"


class TestCipherInitialization:
    def test_creates_with_32_char_key(self):
        cipher = Cipher(VALID_KEY)
        assert cipher is not None

    def test_creates_with_any_length_key(self):
        cipher = Cipher("a" * 16)
        assert cipher is not None
        cipher2 = Cipher("")
        assert cipher2 is not None


class TestCipherRoundTrip:
    def test_encrypt_decrypt_round_trip(self):
        cipher = Cipher(VALID_KEY)
        plaintext = "hola"
        ciphertext = cipher.encrypt(plaintext)
        assert isinstance(ciphertext, str)
        assert ciphertext != plaintext
        assert cipher.decrypt(ciphertext) == plaintext

    def test_empty_string(self):
        cipher = Cipher(VALID_KEY)
        assert cipher.decrypt(cipher.encrypt("")) == ""

    def test_unicode_characters(self):
        cipher = Cipher(VALID_KEY)
        plaintext = "ññññáéíóúüÑ"
        assert cipher.decrypt(cipher.encrypt(plaintext)) == plaintext

    def test_numeric_string(self):
        cipher = Cipher(VALID_KEY)
        plaintext = "1234567890"
        assert cipher.decrypt(cipher.encrypt(plaintext)) == plaintext

    def test_special_characters(self):
        cipher = Cipher(VALID_KEY)
        plaintext = "!@#$%^&*()_+-=[]{}|;':\",./<>?`~"
        assert cipher.decrypt(cipher.encrypt(plaintext)) == plaintext

    def test_long_text(self):
        cipher = Cipher(VALID_KEY)
        plaintext = "a" * 10000
        assert cipher.decrypt(cipher.encrypt(plaintext)) == plaintext


class TestCipherIV:
    def test_different_iv_each_time(self):
        cipher = Cipher(VALID_KEY)
        c1 = cipher.encrypt("hola")
        c2 = cipher.encrypt("hola")
        assert c1 != c2

    def test_decrypt_wrong_key_fails(self):
        cipher1 = Cipher(VALID_KEY)
        cipher2 = Cipher("0123456789abcdef0123456789abcdef")
        with pytest.raises(InvalidToken):
            cipher2.decrypt(cipher1.encrypt("hola"))
