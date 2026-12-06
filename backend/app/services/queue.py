"""ARQ job enqueue helper (shared Redis pool)."""

from __future__ import annotations

import uuid

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from app.config import settings

_pool: ArqRedis | None = None


async def get_pool() -> ArqRedis:
    global _pool
    if _pool is None:
        _pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    return _pool


async def enqueue_ingest(repo_id: uuid.UUID) -> None:
    pool = await get_pool()
    await pool.enqueue_job("ingest_repository_task", str(repo_id))
