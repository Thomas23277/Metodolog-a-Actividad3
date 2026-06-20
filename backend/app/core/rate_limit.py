from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.core.config import Settings
from app.core.exceptions import AppException

_attempts: dict[str, list[datetime]] = defaultdict(list)


class RateLimitError(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="Too many attempts. Try again later.",
            status_code=429,
            detail="Rate limit exceeded",
        )


def check_rate_limit(key: str) -> None:
    settings = Settings()
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(seconds=settings.RATE_LIMIT_WINDOW)
    _attempts[key] = [t for t in _attempts[key] if t > window_start]
    if len(_attempts[key]) >= settings.RATE_LIMIT_ATTEMPTS:
        raise RateLimitError()
    _attempts[key].append(now)
