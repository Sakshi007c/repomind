"""Integration tests for the auth API."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_returns_token(client: AsyncClient):
    r = await client.post(
        "/api/auth/register", json={"email": "a@example.com", "password": "password123"}
    )
    assert r.status_code == 201
    assert r.json()["access_token"]


async def test_duplicate_email_conflicts(client: AsyncClient):
    body = {"email": "dup@example.com", "password": "password123"}
    assert (await client.post("/api/auth/register", json=body)).status_code == 201
    r = await client.post("/api/auth/register", json=body)
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "conflict"


async def test_login_and_me(client: AsyncClient):
    body = {"email": "login@example.com", "password": "password123"}
    await client.post("/api/auth/register", json=body)
    r = await client.post("/api/auth/login", json=body)
    assert r.status_code == 200
    token = r.json()["access_token"]

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "login@example.com"


async def test_login_wrong_password_rejected(client: AsyncClient):
    await client.post(
        "/api/auth/register", json={"email": "wp@example.com", "password": "password123"}
    )
    r = await client.post(
        "/api/auth/login", json={"email": "wp@example.com", "password": "nope"}
    )
    assert r.status_code == 401


async def test_me_requires_token(client: AsyncClient):
    assert (await client.get("/api/auth/me")).status_code == 401
