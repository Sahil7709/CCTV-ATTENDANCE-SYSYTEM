from collections import defaultdict, deque
import datetime as dt
import re
import threading
import time
from typing import Any

import bcrypt
import jwt

from cctv_attendance.core.config import load_settings, validate_jwt_secret

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def validate_safe_id(value: str) -> str:
    cleaned = value.strip()
    if not _SAFE_ID_RE.fullmatch(cleaned):
        raise ValueError("Invalid identifier format.")
    return cleaned


def hash_password(plain_password: str) -> str:
    if len(plain_password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt(rounds=12))
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: str, role: str, email: str) -> tuple[str, int]:
    settings = load_settings()
    secret = validate_jwt_secret(settings.jwt_secret_key)
    now = dt.datetime.now(dt.UTC)
    expires_delta = dt.timedelta(minutes=settings.jwt_expire_minutes)
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    settings = load_settings()
    secret = validate_jwt_secret(settings.jwt_secret_key)
    return jwt.decode(
        token,
        secret,
        algorithms=["HS256"],
        options={"require": ["sub", "role", "exp", "iat"]},
    )


class SlidingWindowRateLimiter:
    """Thread-safe in-memory rate limiter for auth endpoints (use Redis for multi-worker)."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, max_requests: int, window_seconds: float = 60.0) -> bool:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


login_rate_limiter = SlidingWindowRateLimiter()
