"""Unit tests for password hashing, JWT, and opaque API tokens."""

from __future__ import annotations

import datetime as dt

import jwt
import pytest

from app.config import Settings, settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_api_token,
    hash_api_token,
    hash_password,
    verify_password,
)
from app.errors import AuthError


def test_password_hash_roundtrip():
    h = hash_password("hunter2password")
    assert h != "hunter2password"
    assert verify_password("hunter2password", h) is True
    assert verify_password("wrong", h) is False


def test_password_handles_over_72_bytes():
    long = "a" * 200
    h = hash_password(long)
    assert verify_password(long, h) is True


def test_production_rejects_insecure_config():
    # Weak/default secret, wildcard CORS, and debug=on must all fail in prod.
    for kw in (
        {"jwt_secret": "dev-insecure-change-me", "debug": False},
        {"jwt_secret": "short", "debug": False},
        {"jwt_secret": "a" * 64, "cors_origins": "*", "debug": False},
        {"jwt_secret": "a" * 64, "debug": True},
    ):
        with pytest.raises(ValueError):
            Settings(app_env="production", **kw)


def test_production_accepts_strong_config():
    s = Settings(
        app_env="production", jwt_secret="a" * 64,
        cors_origins="https://app.example.com", debug=False,
    )
    assert s.is_production is True


def test_development_allows_weak_defaults():
    # Local dev must boot with the insecure default — the guard is prod-only.
    assert Settings(app_env="development").is_production is False


def test_jwt_roundtrip():
    token = create_access_token("user-123")
    assert decode_access_token(token) == "user-123"


def test_jwt_expired_rejected():
    now = dt.datetime.now(dt.UTC)
    expired = jwt.encode(
        {"sub": "u", "iat": int(now.timestamp()), "exp": int((now - dt.timedelta(hours=1)).timestamp())},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(AuthError):
        decode_access_token(expired)


def test_jwt_tampered_rejected():
    with pytest.raises(AuthError):
        decode_access_token("not.a.jwt")


def test_api_token_shape_and_hash():
    plaintext, prefix, token_hash = generate_api_token()
    assert plaintext.startswith("rmk_")
    assert prefix == plaintext[:12]
    assert token_hash == hash_api_token(plaintext)
    assert len(token_hash) == 64  # sha256 hex


def test_api_tokens_are_unique():
    a, _, _ = generate_api_token()
    b, _, _ = generate_api_token()
    assert a != b
