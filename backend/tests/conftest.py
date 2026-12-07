"""Pytest fixtures.

Spins up an isolated `repomind_test` Postgres database (pgvector enabled),
creates the schema from the ORM metadata, and truncates all tables between
tests. API tests use an httpx client wired to the app with `get_session`
overridden onto the test database.

Requires a running Postgres (docker compose up db). Set TEST_DATABASE_URL to
override the target server.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

import asyncpg
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Import models so every table is registered on Base.metadata.
# NB: `from app import models` (not `import app.models`) so the `app` name
# keeps pointing at the FastAPI instance rather than the package module.
from app import models as _models  # noqa: F401
from app.config import settings
from app.db import Base, get_session
from app.main import app

TEST_DB_NAME = "repomind_test"


def _server_dsn(dbname: str) -> str:
    """asyncpg DSN (no +asyncpg driver tag) pointing at a given database."""
    raw = settings.database_url.replace("+asyncpg", "")
    base, _, _ = raw.rpartition("/")
    return f"{base}/{dbname}"


def _sa_url(dbname: str) -> str:
    base, _, _ = settings.database_url.rpartition("/")
    return f"{base}/{dbname}"


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    # (Re)create the test database from the maintenance database.
    admin = await asyncpg.connect(_server_dsn("repomind"))
    await admin.execute(
        f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)'
    )
    await admin.execute(f'CREATE DATABASE "{TEST_DB_NAME}"')
    await admin.close()

    engine = create_async_engine(_sa_url(TEST_DB_NAME), poolclass=None)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()
    admin = await asyncpg.connect(_server_dsn("repomind"))
    await admin.execute(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)')
    await admin.close()


@pytest_asyncio.fixture
async def _clean(test_engine):
    """Truncate every table before each test for isolation."""
    tables = ", ".join(reversed([t.name for t in Base.metadata.sorted_tables]))
    async with test_engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    yield


@pytest_asyncio.fixture
async def db_session(test_engine, _clean) -> AsyncGenerator[AsyncSession, None]:
    maker = async_sessionmaker(bind=test_engine, expire_on_commit=False, autoflush=False)
    async with maker() as session:
        yield session


@pytest_asyncio.fixture
async def client(test_engine, _clean) -> AsyncGenerator[AsyncClient, None]:
    maker = async_sessionmaker(bind=test_engine, expire_on_commit=False, autoflush=False)

    async def _override() -> AsyncGenerator[AsyncSession, None]:
        async with maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_session] = _override
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def repo_and_user(db_session: AsyncSession):
    """A committed user + a ready repository, for service-level tests."""
    from app.core.security import hash_password
    from app.models import Repository, User

    user = User(email="owner@example.com", password_hash=hash_password("ownerpass123"))
    db_session.add(user)
    await db_session.flush()
    repo = Repository(
        user_id=user.id,
        name="demo/repo",
        remote_url="https://github.com/demo/repo",
        default_branch="main",
        status="ready",
        progress=100,
    )
    db_session.add(repo)
    await db_session.commit()
    return user, repo


@pytest_asyncio.fixture
async def auth_client(client: AsyncClient) -> AsyncClient:
    """A client with a registered user's bearer token attached."""
    resp = await client.post(
        "/api/auth/register",
        json={"email": "tester@example.com", "password": "testpass123"},
    )
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client
