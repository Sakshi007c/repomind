from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.errors import ConflictError
from app.models import User


async def register_user(
    session: AsyncSession, email: str, password: str, display_name: str | None
) -> User:
    email = email.lower().strip()
    existing = await session.scalar(select(User).where(User.email == email))
    if existing:
        raise ConflictError("An account with this email already exists.")
    user = User(
        email=email,
        password_hash=hash_password(password),
        display_name=display_name,
    )
    session.add(user)
    await session.flush()
    return user


async def authenticate_user(session: AsyncSession, email: str, password: str) -> User | None:
    email = email.lower().strip()
    user = await session.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
