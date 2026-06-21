"""
Branch 10 — Alerts tests.

Covers: manual CRUD, stats, resolve, team isolation, auth guards.
Alert engine (auto-alerts) is tested functionally via the /engine/run endpoint.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

BASE = "/api"
ALERTS = f"{BASE}/alerts"
AUTH = f"{BASE}/auth"


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _register(client: AsyncClient, email: str = "alice@lab.be") -> tuple[dict, str]:
    r = await client.post(f"{AUTH}/register", json={
        "email": email, "password": "secret123", "name": "Alice", "role": "Chercheur",
    })
    assert r.status_code == 201, r.text
    data = r.json()
    token = data["access_token"]
    tr = await client.post(f"{BASE}/teams", json={"name": "Test Lab"}, headers=_auth(token))
    if tr.status_code == 201:
        data["invite_code"] = tr.json().get("invite_code")
    return data, token


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _create_alert(client: AsyncClient, token: str, **overrides) -> dict:
    payload = {
        "title": "Alerte test",
        "message": "Ceci est une alerte de test.",
        "level": "warning",
        "priority": "medium",
        **overrides,
    }
    r = await client.post(ALERTS, json=payload, headers=_auth(token))
    assert r.status_code == 201, r.text
    return r.json()


# ══════════════════════════════════════════════════════════════════════════════
# Create
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_create_manual_alert_success(client: AsyncClient):
    """POST /alerts returns 201 with correct fields."""
    _, token = await _register(client)
    alert = await _create_alert(client, token)

    assert alert["title"] == "Alerte test"
    assert alert["type"] == "manual"
    assert alert["resolved"] is False
    assert alert["level"] == "warning"
    assert "id" in alert


@pytest.mark.asyncio
async def test_create_alert_invalid_level(client: AsyncClient):
    """Unknown level is rejected with 422."""
    _, token = await _register(client)
    r = await client.post(ALERTS, json={
        "title": "X", "message": "Y", "level": "super_critical",
    }, headers=_auth(token))
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_create_alert_requires_auth(client: AsyncClient):
    """Unauthenticated POST returns 401."""
    r = await client.post(ALERTS, json={"title": "X", "message": "Y"})
    assert r.status_code == 401


# ══════════════════════════════════════════════════════════════════════════════
# List / Stats
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_list_alerts_tabs(client: AsyncClient):
    """Different tabs return different subsets."""
    _, token = await _register(client)
    await _create_alert(client, token, level="critical")
    await _create_alert(client, token, level="info")

    r_all = await client.get(f"{ALERTS}?tab=all", headers=_auth(token))
    assert r_all.json()["total"] == 2

    r_manual = await client.get(f"{ALERTS}?tab=manual", headers=_auth(token))
    assert r_manual.json()["total"] == 2

    r_auto = await client.get(f"{ALERTS}?tab=auto", headers=_auth(token))
    assert r_auto.json()["total"] == 0


@pytest.mark.asyncio
async def test_list_alerts_paginated(client: AsyncClient):
    """Pagination controls total/pages/items length."""
    _, token = await _register(client)
    for i in range(5):
        await _create_alert(client, token, title=f"Alert {i}")

    r = await client.get(f"{ALERTS}?page=1&limit=3", headers=_auth(token))
    data = r.json()
    assert data["total"] == 5
    assert data["pages"] == 2
    assert len(data["items"]) == 3


@pytest.mark.asyncio
async def test_get_stats(client: AsyncClient):
    """GET /alerts/stats returns correct aggregated counts."""
    _, token = await _register(client)
    await _create_alert(client, token, level="critical")
    await _create_alert(client, token, level="warning")
    await _create_alert(client, token, level="info")

    r = await client.get(f"{ALERTS}/stats", headers=_auth(token))
    assert r.status_code == 200
    stats = r.json()
    assert stats["unresolved"] == 3
    assert stats["critical"] == 1
    assert stats["warning"] == 1
    assert stats["info"] == 1
    assert stats["manual"] == 3


# ══════════════════════════════════════════════════════════════════════════════
# Single alert
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_alert_single(client: AsyncClient):
    """GET /alerts/{id} returns the alert."""
    _, token = await _register(client)
    created = await _create_alert(client, token)
    r = await client.get(f"{ALERTS}/{created['id']}", headers=_auth(token))
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


@pytest.mark.asyncio
async def test_get_alert_not_found(client: AsyncClient):
    """GET with unknown UUID returns 404."""
    import uuid
    _, token = await _register(client)
    r = await client.get(f"{ALERTS}/{uuid.uuid4()}", headers=_auth(token))
    assert r.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# Resolve
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_resolve_alert(client: AsyncClient):
    """POST /resolve marks alert resolved and moves it out of default list."""
    _, token = await _register(client)
    alert = await _create_alert(client, token)
    assert alert["resolved"] is False

    r = await client.post(f"{ALERTS}/{alert['id']}/resolve", headers=_auth(token))
    assert r.status_code == 200
    resolved = r.json()
    assert resolved["resolved"] is True
    assert resolved["resolved_at"] is not None
    assert resolved["resolved_by"] is not None

    # Should no longer appear in "all" tab
    r_list = await client.get(f"{ALERTS}?tab=all", headers=_auth(token))
    assert r_list.json()["total"] == 0

    # Should appear in "resolved" tab
    r_resolved = await client.get(f"{ALERTS}?tab=resolved", headers=_auth(token))
    assert r_resolved.json()["total"] == 1


@pytest.mark.asyncio
async def test_resolve_already_resolved(client: AsyncClient):
    """Resolving an already-resolved alert returns 403."""
    _, token = await _register(client)
    alert = await _create_alert(client, token)
    await client.post(f"{ALERTS}/{alert['id']}/resolve", headers=_auth(token))

    r = await client.post(f"{ALERTS}/{alert['id']}/resolve", headers=_auth(token))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_stats_after_resolve(client: AsyncClient):
    """Stats reflect resolved state immediately."""
    _, token = await _register(client)
    alert = await _create_alert(client, token, level="critical")

    stats_before = (await client.get(f"{ALERTS}/stats", headers=_auth(token))).json()
    assert stats_before["critical"] == 1

    await client.post(f"{ALERTS}/{alert['id']}/resolve", headers=_auth(token))

    stats_after = (await client.get(f"{ALERTS}/stats", headers=_auth(token))).json()
    assert stats_after["critical"] == 0
    assert stats_after["unresolved"] == 0


# ══════════════════════════════════════════════════════════════════════════════
# Delete
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_delete_own_alert(client: AsyncClient):
    """Creator can delete their own alert."""
    _, token = await _register(client)
    alert = await _create_alert(client, token)
    r = await client.delete(f"{ALERTS}/{alert['id']}", headers=_auth(token))
    assert r.status_code == 204

    r2 = await client.get(f"{ALERTS}/{alert['id']}", headers=_auth(token))
    assert r2.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# Team isolation
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_team_isolation(client: AsyncClient):
    """User B cannot see, resolve, or delete User A's alerts."""
    _, token_a = await _register(client, email="alice@lab.be")
    _, token_b = await _register(client, email="bob@lab.be")

    alert = await _create_alert(client, token_a)

    # B's list is empty
    r_list = await client.get(ALERTS, headers=_auth(token_b))
    assert r_list.json()["total"] == 0

    # B gets 404 on direct access
    r_get = await client.get(f"{ALERTS}/{alert['id']}", headers=_auth(token_b))
    assert r_get.status_code == 404

    # B cannot resolve A's alert
    r_resolve = await client.post(f"{ALERTS}/{alert['id']}/resolve", headers=_auth(token_b))
    assert r_resolve.status_code == 404

    # B cannot delete A's alert
    r_del = await client.delete(f"{ALERTS}/{alert['id']}", headers=_auth(token_b))
    assert r_del.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# Mentions tab
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_mentions_tab_shows_mentioned_user(client: AsyncClient):
    """Alerts mentioning the current user appear in the 'mentions' tab."""
    data_a, token_a = await _register(client, email="alice@lab.be")

    # Bob registers and joins Alice's team (mentions are team-scoped)
    r_bob = await client.post(f"{AUTH}/register", json={
        "email": "bob@lab.be", "password": "secret123", "name": "Bob", "role": "Chercheur",
    })
    data_b = r_bob.json()
    token_b = data_b["access_token"]
    await client.post(f"{BASE}/teams/join", json={"invite_code": data_a["invite_code"]},
                      headers=_auth(token_b))

    user_b_id = data_b["user"]["id"]

    # Alice creates an alert mentioning Bob
    await _create_alert(client, token_a, mentions=[user_b_id])

    # Bob's mentions tab shows the alert
    r = await client.get(f"{ALERTS}?tab=mentions", headers=_auth(token_b))
    assert r.json()["total"] == 1

    # Alice's mentions tab is empty (she wasn't mentioned)
    r_a = await client.get(f"{ALERTS}?tab=mentions", headers=_auth(token_a))
    assert r_a.json()["total"] == 0
