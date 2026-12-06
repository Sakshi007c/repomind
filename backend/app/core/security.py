"""Password hashing (bcrypt) and JWT access tokens."""

from __future__ import annotations

import datetime as dt
import hashlib
import secrets

import bcrypt
import jwt

from app.config import settings
from app.errors import AuthError

_BCRYPT_MAX_BYTES = 72


def hash_password(password: str) -> str:
    pw = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(pw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        pw = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
        return bcrypt.checkpw(pw, password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str) -> str:
    now = dt.datetime.now(dt.UTC)
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + dt.timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise AuthError("Token has expired") from None
    except jwt.PyJWTError:
        raise AuthError("Invalid token") from None
    sub = payload.get("sub")
    if not sub:
        raise AuthError("Invalid token payload")
    return sub


# --- Opaque API tokens (for MCP / programmatic access) ---

_TOKEN_PREFIX = "rmk_"


def generate_api_token() -> tuple[str, str, str]:
    """Return (plaintext, prefix, sha256_hash). Plaintext shown once."""
    raw = _TOKEN_PREFIX + secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return raw, raw[:12], token_hash


def hash_api_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
