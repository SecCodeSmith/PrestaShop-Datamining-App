"""Test setup: configure env BEFORE any app module is imported.

Sets a throwaway Fernet key + JWT secret and dials Argon2 down to fast params so the hashing
tests aren't slow.
"""
import os

from cryptography.fernet import Fernet

os.environ.setdefault("SECRETS_ENCRYPTION_KEY", Fernet.generate_key().decode())
os.environ.setdefault("JWT_SECRET", "test-secret-key")
os.environ.setdefault("ARGON2_TIME_COST", "1")
os.environ.setdefault("ARGON2_MEMORY_COST", "8")
os.environ.setdefault("ARGON2_PARALLELISM", "1")
