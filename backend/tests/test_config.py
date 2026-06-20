import os

import pytest
from pydantic import ValidationError


class TestSettingsValidation:
    def test_valid_settings_load(self):
        from app.core.config import Settings
        settings = Settings(
            DATABASE_URL="postgresql+asyncpg://u:p@localhost/db",
            SECRET_KEY="a" * 32,
            ENCRYPTION_KEY="b" * 32,
        )
        assert settings.DATABASE_URL == "postgresql+asyncpg://u:p@localhost/db"
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15

    def test_secret_key_too_short_raises(self):
        from app.core.config import Settings
        with pytest.raises(ValidationError, match="at least 32 characters"):
            Settings(
                DATABASE_URL="postgresql+asyncpg://u:p@localhost/db",
                SECRET_KEY="short",
                ENCRYPTION_KEY="b" * 32,
            )

    def test_encryption_key_wrong_length_raises(self):
        from app.core.config import Settings
        with pytest.raises(ValidationError, match="exactly 32 characters"):
            Settings(
                DATABASE_URL="postgresql+asyncpg://u:p@localhost/db",
                SECRET_KEY="a" * 32,
                ENCRYPTION_KEY="short",
            )

    def test_invalid_token_expire_minutes_raises(self):
        from app.core.config import Settings
        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql+asyncpg://u:p@localhost/db",
                SECRET_KEY="a" * 32,
                ENCRYPTION_KEY="b" * 32,
                ACCESS_TOKEN_EXPIRE_MINUTES=-1,
            )

    def test_extra_field_forbidden(self):
        from app.core.config import Settings
        with pytest.raises(ValidationError, match="extra_forbidden"):
            Settings(
                DATABASE_URL="postgresql+asyncpg://u:p@localhost/db",
                SECRET_KEY="a" * 32,
                ENCRYPTION_KEY="b" * 32,
                UNKNOWN_FIELD="value",
            )

    def test_access_token_default_is_15(self):
        from app.core.config import Settings
        settings = Settings(
            DATABASE_URL="postgresql+asyncpg://u:p@localhost/db",
            SECRET_KEY="a" * 32,
            ENCRYPTION_KEY="b" * 32,
        )
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15
