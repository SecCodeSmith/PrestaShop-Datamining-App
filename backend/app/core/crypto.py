"""Fernet symmetric encryption for third-party secrets stored at rest.

Used for the PrestaShop DB password, PrestaShop API key, and SMTP password. The key comes
from SECRETS_ENCRYPTION_KEY (a urlsafe base64 32-byte Fernet key). Empty inputs pass through
as empty strings so blank optional fields don't error.
"""
from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


def _fernet() -> Fernet:
    key = settings.secrets_encryption_key
    if not key:
        raise RuntimeError(
            "SECRETS_ENCRYPTION_KEY is not set. Generate one with: "
            "python -c \"from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())\""
        )
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_secret(plaintext: str) -> str:
    if not plaintext:
        return ""
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt_secret(token: str) -> str:
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:  # pragma: no cover - config error surface
        raise RuntimeError(
            "Failed to decrypt a stored secret. The SECRETS_ENCRYPTION_KEY may have changed."
        ) from exc
