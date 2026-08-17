"""Password hashing (Argon2id) and JWT issuing/verification.

The user's requirement was a "strong hash, min 20 times". Argon2id is memory-hard, so its
security comes from memory + passes rather than a raw loop count; we honour the requirement
literally by defaulting `time_cost` (number of passes) to 20, and keep all three work
factors configurable via environment variables.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.config import settings

_ph = PasswordHasher(
    time_cost=settings.argon2_time_cost,
    memory_cost=settings.argon2_memory_cost,
    parallelism=settings.argon2_parallelism,
)


def hash_password(password: str) -> str:
    """Return an Argon2id encoded hash of the password."""
    return _ph.hash(password)


def verify_password(password: str, encoded_hash: str) -> bool:
    """Verify a password against its stored Argon2id hash."""
    try:
        _ph.verify(encoded_hash, password)
        return True
    except (VerifyMismatchError, InvalidHashError):
        return False


def needs_rehash(encoded_hash: str) -> bool:
    """True if the stored hash was made with weaker params than the current policy."""
    try:
        return _ph.check_needs_rehash(encoded_hash)
    except InvalidHashError:
        return True


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode/verify a JWT. Raises jwt.PyJWTError on failure."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
