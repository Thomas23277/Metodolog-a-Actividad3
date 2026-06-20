import os
from unittest.mock import patch

import pytest
from pydantic import ValidationError


class TestConfigNewFields:
    def test_refresh_token_default(self):
        from app.core.config import Settings
        settings = Settings(
            DATABASE_URL="postgresql+asyncpg://u:p@localhost:5432/db",
            SECRET_KEY="x" * 32,
            ENCRYPTION_KEY="x" * 32,
        )
        assert settings.REFRESH_TOKEN_EXPIRE_MINUTES == 1440

    def test_rate_limit_attempts_default(self):
        from app.core.config import Settings
        settings = Settings(
            DATABASE_URL="postgresql+asyncpg://u:p@localhost:5432/db",
            SECRET_KEY="x" * 32,
            ENCRYPTION_KEY="x" * 32,
        )
        assert settings.RATE_LIMIT_ATTEMPTS == 5

    def test_rate_limit_window_default(self):
        from app.core.config import Settings
        settings = Settings(
            DATABASE_URL="postgresql+asyncpg://u:p@localhost:5432/db",
            SECRET_KEY="x" * 32,
            ENCRYPTION_KEY="x" * 32,
        )
        assert settings.RATE_LIMIT_WINDOW == 60

    def test_invalid_refresh_token_rejected(self):
        from app.core.config import Settings
        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql+asyncpg://u:p@localhost:5432/db",
                SECRET_KEY="x" * 32,
                ENCRYPTION_KEY="x" * 32,
                REFRESH_TOKEN_EXPIRE_MINUTES=0,
            )

    def test_env_override_works(self):
        from app.core.config import Settings
        settings = Settings(
            DATABASE_URL="postgresql+asyncpg://u:p@localhost:5432/db",
            SECRET_KEY="x" * 32,
            ENCRYPTION_KEY="x" * 32,
            REFRESH_TOKEN_EXPIRE_MINUTES=720,
        )
        assert settings.REFRESH_TOKEN_EXPIRE_MINUTES == 720
