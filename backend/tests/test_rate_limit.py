import os
from datetime import datetime, timedelta, timezone

import pytest

from app.core.rate_limit import RateLimitError, check_rate_limit


class TestRateLimitInMemory:
    def test_five_attempts_ok(self):
        from app.core.rate_limit import _attempts
        key = "127.0.0.1:test@test.com"
        _attempts[key] = []
        for _ in range(5):
            check_rate_limit(key)

    def test_sixth_attempt_raises(self):
        from app.core.rate_limit import _attempts
        key = "127.0.0.1:raise@test.com"
        _attempts[key] = []
        for _ in range(5):
            check_rate_limit(key)
        with pytest.raises(RateLimitError):
            check_rate_limit(key)

    def test_different_keys_dont_interfere(self):
        from app.core.rate_limit import _attempts
        key1 = "ip1:user1@test.com"
        key2 = "ip2:user2@test.com"
        _attempts[key1] = []
        _attempts[key2] = []
        for _ in range(5):
            check_rate_limit(key1)
        # key2 should still be fine
        check_rate_limit(key2)
        # key1 should raise
        with pytest.raises(RateLimitError):
            check_rate_limit(key1)

    def test_window_clears_after_time(self):
        from app.core.rate_limit import _attempts
        key = "127.0.0.1:window@test.com"
        from app.core.config import Settings
        settings = Settings()
        _attempts[key] = [
            datetime.now(timezone.utc) - timedelta(seconds=settings.RATE_LIMIT_WINDOW + 1)
        ] * 5
        check_rate_limit(key)

    def test_rate_limit_error_status(self):
        err = RateLimitError()
        assert err.status_code == 429
        assert "Too many attempts" in err.message


class TestRateLimitEdgeCases:
    def test_empty_key(self):
        check_rate_limit("")
        check_rate_limit("")
