from app.core.crypto import decrypt_secret, encrypt_secret


def test_encrypt_decrypt_roundtrip():
    token = encrypt_secret("hunter2")
    assert token != "hunter2"
    assert decrypt_secret(token) == "hunter2"


def test_empty_passthrough():
    assert encrypt_secret("") == ""
    assert decrypt_secret("") == ""
