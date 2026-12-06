"""Free-tier daily query limiting."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.errors import RateLimitError
from app.models import UsageCounter, User


async def enforce_query_quota(session: AsyncSession, user: User) -> int:
    today = dt.datetime.now(dt.UTC).date()
    counter = await session.scalar(
        select(UsageCounter).where(
            UsageCounter.user_id == user.id, UsageCounter.day == today
        )
    )
    if counter is None:
        counter = UsageCounter(user_id=user.id, day=today, queries_count=0)
        session.add(counter)

    if counter.queries_count >= settings.free_tier_daily_queries:
        raise RateLimitError(
            f"Daily query limit reached ({settings.free_tier_daily_queries}). Resets at UTC midnight."
        )
    counter.queries_count += 1
    await session.flush()
    return settings.free_tier_daily_queries - counter.queries_count
