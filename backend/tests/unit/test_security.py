from __future__ import annotations

import time

import jwt
import pytest

from app.core.exceptions import AuthenticationError
from app.core.security import PasswordHasher, TokenService


def test_password_hash_and_verify():
    hasher = PasswordHasher(rounds=4)
    hashed = hasher.hash("S3cret!pass")
    assert hashed != "S3cret!pass"
    assert hasher.verify("S3cret!pass", hashed)
    assert not hasher.verify("wrong", hashed)


def test_verify_with_garbage_hash_returns_false():
    assert not PasswordHasher(rounds=4).verify("x", "not-a-bcrypt-hash")


def test_token_roundtrip():
    tokens = TokenService("secret-secret-secret-secret-secret-0")
    payload = tokens.decode(tokens.create_token("42", "SUPERVISEUR"))
    assert payload["sub"] == "42"
    assert payload["role"] == "SUPERVISEUR"


def test_token_with_wrong_secret_is_rejected():
    token = TokenService("secret-a-secret-a-secret-a-secret-a-0").create_token("1", "UTILISATEUR")
    with pytest.raises(AuthenticationError):
        TokenService("secret-b-secret-b-secret-b-secret-b-0").decode(token)


def test_expired_token_is_rejected():
    expired = jwt.encode({"sub": "1", "exp": int(time.time()) - 10}, "secret-secret-secret-secret-secret-0", algorithm="HS256")
    with pytest.raises(AuthenticationError):
        TokenService("secret-secret-secret-secret-secret-0").decode(expired)
