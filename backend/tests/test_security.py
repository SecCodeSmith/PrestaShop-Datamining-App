from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    needs_rehash,
    verify_password,
)


def test_hash_and_verify_roundtrip():
    h = hash_password("s3cret-password")
    assert h != "s3cret-password"
    assert h.startswith("$argon2id$")
    assert verify_password("s3cret-password", h)
    assert not verify_password("wrong", h)


def test_needs_rehash_detects_weaker_params():
    # A hash made with the current (test) params should not need rehashing.
    h = hash_password("abc12345")
    assert needs_rehash(h) is False
    # A structurally invalid hash is treated as needing a rehash.
    assert needs_rehash("not-a-hash") is True


def test_jwt_roundtrip():
    token = create_access_token("42", extra={"role": "admin"})
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "admin"
