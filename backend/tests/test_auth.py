"""
Branch 2 — Authentication tests (12 tests).
All tests use the `client` fixture from conftest.py (clean DB per test).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken

BASE = "/api/auth"

# ── Helpers ───────────────────────────────────────────────────────────────────

async def _register(client: AsyncClient, email: str = "alice@lab.be") -> dict:
    r = await client.post(f"{BASE}/register", json={
        "email": email,
        "password": "secret123",
        "name": "Alice",
        "role": "Chercheur",
    })
    return r.json()


# ── Register ──────────────────────────────────────────────────────────────────

async def test_register_success(client: AsyncClient):
    r = await client.post(f"{BASE}/register", json={
        "email": "alice@lab.be",
        "password": "secret123",
        "name": "Alice",
        "role": "PhD",
        "lab": "Neurosciences",
    })
    assert r.status_code == 201
    data = r.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "alice@lab.be"
    assert data["user"]["name"] == "Alice"
    assert data["user"]["role"] == "PhD"
    assert data["user"]["lab"] == "Neurosciences"
    assert "hashed_password" not in data["user"]


async def test_register_duplicate_email(client: AsyncClient):
    payload = {"email": "bob@lab.be", "password": "secret123", "name": "Bob"}
    r1 = await client.post(f"{BASE}/register", json=payload)
    assert r1.status_code == 201

    r2 = await client.post(f"{BASE}/register", json=payload)
    assert r2.status_code == 409
    assert "déjà utilisé" in r2.json()["detail"]


async def test_register_missing_fields(client: AsyncClient):
    # Missing name and password → Pydantic validation error
    r = await client.post(f"{BASE}/register", json={"email": "missing@lab.be"})
    assert r.status_code == 422


async def test_register_weak_password(client: AsyncClient):
    r = await client.post(f"{BASE}/register", json={
        "email": "weak@lab.be",
        "password": "abc",
        "name": "Weak",
    })
    assert r.status_code == 400
    assert "trop court" in r.json()["detail"]


# ── Login ─────────────────────────────────────────────────────────────────────

async def test_login_success(client: AsyncClient):
    await _register(client, "charlie@lab.be")

    r = await client.post(f"{BASE}/login", json={
        "email": "charlie@lab.be",
        "password": "secret123",
    })
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "charlie@lab.be"


async def test_login_wrong_password(client: AsyncClient):
    await _register(client, "dave@lab.be")

    r = await client.post(f"{BASE}/login", json={
        "email": "dave@lab.be",
        "password": "wrongpassword",
    })
    assert r.status_code == 401
    assert "incorrect" in r.json()["detail"]


async def test_login_nonexistent_user(client: AsyncClient):
    r = await client.post(f"{BASE}/login", json={
        "email": "ghost@lab.be",
        "password": "anything123",
    })
    # No more user enumeration: same 401 error as wrong password
    assert r.status_code == 401
    assert "incorrect" in r.json()["detail"]


# ── Refresh token ─────────────────────────────────────────────────────────────

async def test_refresh_token_success(client: AsyncClient):
    data = await _register(client, "eve@lab.be")
    old_refresh = data["refresh_token"]

    r = await client.post(f"{BASE}/refresh", json={"refresh_token": old_refresh})
    assert r.status_code == 200
    new_data = r.json()
    assert "access_token" in new_data
    assert "refresh_token" in new_data
    # New tokens must be different
    assert new_data["access_token"] != data["access_token"]
    assert new_data["refresh_token"] != old_refresh

    # Old refresh token must be invalidated (rotation)
    r2 = await client.post(f"{BASE}/refresh", json={"refresh_token": old_refresh})
    assert r2.status_code == 401


async def test_refresh_token_expired(client: AsyncClient, db: AsyncSession):
    data = await _register(client, "frank@lab.be")
    user_id = uuid.UUID(data["user"]["id"])

    # Insert an already-expired refresh token directly into the test DB
    expired_token = RefreshToken(
        user_id=user_id,
        jti=str(uuid.uuid4()),
        token="expired.refresh.token.string",
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db.add(expired_token)
    await db.commit()

    r = await client.post(f"{BASE}/refresh", json={"refresh_token": "expired.refresh.token.string"})
    assert r.status_code == 401
    assert "expiré" in r.json()["detail"]


# ── Protected routes ──────────────────────────────────────────────────────────

async def test_protected_route_no_token(client: AsyncClient):
    r = await client.get(f"{BASE}/me")
    assert r.status_code == 403


async def test_protected_route_valid_token(client: AsyncClient):
    data = await _register(client, "grace@lab.be")
    token = data["access_token"]

    r = await client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "grace@lab.be"


# ── Profile update ────────────────────────────────────────────────────────────

async def test_update_profile(client: AsyncClient):
    data = await _register(client, "henry@lab.be")
    token = data["access_token"]

    r = await client.patch(
        f"{BASE}/me",
        json={"name": "Henry Updated", "role": "PI", "lab": "Génétique ULiège"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    updated = r.json()
    assert updated["name"] == "Henry Updated"
    assert updated["role"] == "PI"
    assert updated["lab"] == "Génétique ULiège"

    # Verify persisted — re-fetch /me
    r2 = await client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {token}"})
    assert r2.json()["name"] == "Henry Updated"
