"""ARQ background worker.

Task functions are registered here. M2 adds `ingest_repository`.
"""

from __future__ import annotations

import uuid

from arq.connections import RedisSettings

from app.config import settings
from app.logging_config import configure_logging, get_logger

configure_logging("DEBUG" if settings.debug else "INFO")
log = get_logger("app.worker")


async def ping(ctx) -> str:
    return "pong"


async def ingest_repository_task(ctx, repo_id: str) -> None:
    """Clone + index a repository (runs the ingestion pipeline)."""
    from app.db import SessionLocal
    from app.services.ingestion.pipeline import ingest_repository

    async with SessionLocal() as session:
        await ingest_repository(session, uuid.UUID(repo_id))


async def startup(ctx) -> None:
    log.info("ARQ worker started")


async def shutdown(ctx) -> None:
    log.info("ARQ worker stopped")


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    on_startup = startup
    on_shutdown = shutdown
    functions = [ping, ingest_repository_task]
    max_jobs = 4
    job_timeout = settings.clone_timeout_seconds + 600
