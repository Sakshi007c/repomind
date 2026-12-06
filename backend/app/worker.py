"""ARQ background worker.

Task functions are registered here. M2 adds `ingest_repository`.
"""

from __future__ import annotations

from arq.connections import RedisSettings

from app.config import settings
from app.logging_config import configure_logging, get_logger

configure_logging("DEBUG" if settings.debug else "INFO")
log = get_logger("app.worker")


async def ping(ctx) -> str:
    return "pong"


async def startup(ctx) -> None:
    log.info("ARQ worker started")


async def shutdown(ctx) -> None:
    log.info("ARQ worker stopped")


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    on_startup = startup
    on_shutdown = shutdown
    functions = [ping]  # extended in M2 with ingest_repository
    max_jobs = 4
    job_timeout = settings.clone_timeout_seconds + 600
