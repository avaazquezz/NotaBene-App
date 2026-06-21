"""
Branch 9 — Protocols tests.

Covers: CRUD, archive toggle, duplicate, link-to-experiment,
bulk import, team isolation, and auth guards.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

BASE = "/api"
PROTO = f"{BASE}/protocols"
AUTH = f"{BASE}/auth"
EXP = f"{BASE}/experiments"


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _register(
    client: AsyncClient,
    email: str = "alice@lab.be",
    password: str = "secret123",
) -> tuple[dict, str]:
    """Register user and create a team. Returns (response_json, access_token)."""
    r = await client.post(f"{AUTH}/register", json={
        "email": email,
        "password": password,
        "name": "Alice",
        "role": "Chercheur",
    })
    assert r.status_code == 201, r.text
    data = r.json()
    token = data["access_token"]
    tr = await client.post(f"{BASE}/teams", json={"name": "Test Lab"},
                           headers={"Authorization": f"Bearer {token}"})
    if tr.status_code == 201:
        data["invite_code"] = tr.json().get("invite_code")
    return data, token


async def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _create_protocol(
    client: AsyncClient,
    token: str,
    **overrides,
) -> dict:
    payload = {
        "name": "Western Blot standard",
        "category": "Western Blot",
        "description": "Protocole standard pour WB.",
        "steps": "1. Lyse les cellules\n2. SDS-PAGE\n3. Transfert\n4. Blocking\n5. Anticorps primaire\n6. Anticorps secondaire\n7. Révélation",
        "tags": ["wb", "protéines"],
        "reagents": "RIPA buffer, Laemmli, PVDF membrane",
        "conditions": "4°C overnight pour anticorps primaire",
        **overrides,
    }
    r = await client.post(PROTO, json=payload, headers=await _auth(token))
    assert r.status_code == 201, r.text
    return r.json()


async def _create_experiment(client: AsyncClient, token: str) -> dict:
    r = await client.post(EXP, json={
        "title": "Test Exp for Protocol Link",
        "type": "Western Blot",
        "status": "En cours",
    }, headers=await _auth(token))
    assert r.status_code == 201, r.text
    return r.json()


# ══════════════════════════════════════════════════════════════════════════════
# Create
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_create_protocol_success(client: AsyncClient):
    """POST /protocols returns 201 with all fields."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)

    assert proto["name"] == "Western Blot standard"
    assert proto["category"] == "Western Blot"
    assert "wb" in proto["tags"]
    assert proto["archived"] is False
    assert proto["usage_count"] == 0
    assert proto["step_count"] == 7
    assert proto["has_reagents"] is True
    assert "id" in proto
    assert "team_id" in proto


@pytest.mark.asyncio
async def test_create_protocol_requires_name(client: AsyncClient):
    """Name is required — empty name returns 422."""
    _, token = await _register(client)
    r = await client.post(PROTO, json={"name": " "}, headers=await _auth(token))
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_create_protocol_requires_auth(client: AsyncClient):
    """Unauthenticated POST returns 401."""
    r = await client.post(PROTO, json={"name": "Test"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_create_protocol_normalises_tags(client: AsyncClient):
    """Tags are lowercased and deduplicated whitespace is stripped."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token, tags=["  PCR  ", "WB", "wb"])
    assert "pcr" in proto["tags"]
    assert "wb" in proto["tags"]


# ══════════════════════════════════════════════════════════════════════════════
# Read
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_list_protocols_paginated(client: AsyncClient):
    """GET /protocols returns paginated list."""
    _, token = await _register(client)
    await _create_protocol(client, token, name="Proto A")
    await _create_protocol(client, token, name="Proto B")
    await _create_protocol(client, token, name="Proto C")

    r = await client.get(f"{PROTO}?page=1&limit=2", headers=await _auth(token))
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 3
    assert data["pages"] == 2
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_list_protocols_filter_by_category(client: AsyncClient):
    """category filter narrows results."""
    _, token = await _register(client)
    await _create_protocol(client, token, name="WB proto", category="Western Blot")
    await _create_protocol(client, token, name="PCR proto", category="PCR")

    r = await client.get(f"{PROTO}?category=PCR", headers=await _auth(token))
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "PCR proto"


@pytest.mark.asyncio
async def test_list_protocols_search(client: AsyncClient):
    """search parameter does full-text match on name/description."""
    _, token = await _register(client)
    await _create_protocol(client, token, name="Flow cytometry FACS")
    await _create_protocol(client, token, name="Western Blot")

    r = await client.get(f"{PROTO}?search=FACS", headers=await _auth(token))
    assert r.status_code == 200
    assert r.json()["total"] == 1


@pytest.mark.asyncio
async def test_get_protocol_single(client: AsyncClient):
    """GET /protocols/{id} returns full ProtocolOut."""
    _, token = await _register(client)
    created = await _create_protocol(client, token)

    r = await client.get(f"{PROTO}/{created['id']}", headers=await _auth(token))
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == created["id"]
    assert data["steps"] is not None
    assert data["step_count"] == 7


@pytest.mark.asyncio
async def test_get_protocol_not_found(client: AsyncClient):
    """GET with unknown UUID returns 404."""
    _, token = await _register(client)
    import uuid
    r = await client.get(f"{PROTO}/{uuid.uuid4()}", headers=await _auth(token))
    assert r.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# Update
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_protocol_partial(client: AsyncClient):
    """PATCH only updates supplied fields."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)

    r = await client.patch(
        f"{PROTO}/{proto['id']}",
        json={"name": "WB v2", "tags": ["wb", "updated"]},
        headers=await _auth(token),
    )
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "WB v2"
    assert "updated" in data["tags"]
    # description unchanged
    assert data["description"] == proto["description"]


@pytest.mark.asyncio
async def test_update_protocol_empty_body_rejected(client: AsyncClient):
    """PATCH with no fields returns 400."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)
    r = await client.patch(f"{PROTO}/{proto['id']}", json={}, headers=await _auth(token))
    assert r.status_code == 400


# ══════════════════════════════════════════════════════════════════════════════
# Delete
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_delete_protocol(client: AsyncClient):
    """DELETE returns 204 and subsequent GET returns 404."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)

    r = await client.delete(f"{PROTO}/{proto['id']}", headers=await _auth(token))
    assert r.status_code == 204

    r2 = await client.get(f"{PROTO}/{proto['id']}", headers=await _auth(token))
    assert r2.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# Archive
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_archive_toggle(client: AsyncClient):
    """POST /archive toggles archived flag back and forth."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)
    assert proto["archived"] is False

    r = await client.post(f"{PROTO}/{proto['id']}/archive", headers=await _auth(token))
    assert r.status_code == 200
    assert r.json()["archived"] is True

    # Toggle back
    r2 = await client.post(f"{PROTO}/{proto['id']}/archive", headers=await _auth(token))
    assert r2.status_code == 200
    assert r2.json()["archived"] is False


@pytest.mark.asyncio
async def test_archived_protocols_hidden_by_default(client: AsyncClient):
    """Archived protocols don't appear in default list."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)
    await client.post(f"{PROTO}/{proto['id']}/archive", headers=await _auth(token))

    r = await client.get(PROTO, headers=await _auth(token))
    assert r.json()["total"] == 0

    r_archived = await client.get(f"{PROTO}?archived=true", headers=await _auth(token))
    assert r_archived.json()["total"] == 1


# ══════════════════════════════════════════════════════════════════════════════
# Duplicate
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_duplicate_protocol(client: AsyncClient):
    """POST /duplicate creates a copy with '(Copie)' suffix, zeroed usage_count."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)

    r = await client.post(f"{PROTO}/{proto['id']}/duplicate", headers=await _auth(token))
    assert r.status_code == 201
    copy = r.json()
    assert copy["name"] == "Western Blot standard (Copie)"
    assert copy["usage_count"] == 0
    assert copy["archived"] is False
    assert copy["id"] != proto["id"]
    assert copy["steps"] == proto["steps"]
    assert copy["reagents"] == proto["reagents"]


# ══════════════════════════════════════════════════════════════════════════════
# Link to experiment
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_link_to_experiment(client: AsyncClient):
    """POST /link increments usage_count and links protocol to experiment."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)
    exp = await _create_experiment(client, token)

    r = await client.post(
        f"{PROTO}/{proto['id']}/link",
        json={"experiment_id": exp["id"]},
        headers=await _auth(token),
    )
    assert r.status_code == 200
    assert r.json()["usage_count"] == 1

    # Verify experiment now carries the linked_protocol_id
    r_exp = await client.get(f"{EXP}/{exp['id']}", headers=await _auth(token))
    assert r_exp.status_code == 200
    assert r_exp.json()["linked_protocol_id"] == proto["id"]
    assert r_exp.json()["linked_protocol_name"] == proto["name"]


@pytest.mark.asyncio
async def test_link_to_nonexistent_experiment(client: AsyncClient):
    """Linking to a non-existent experiment returns 404."""
    _, token = await _register(client)
    proto = await _create_protocol(client, token)
    import uuid
    r = await client.post(
        f"{PROTO}/{proto['id']}/link",
        json={"experiment_id": str(uuid.uuid4())},
        headers=await _auth(token),
    )
    assert r.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# Metadata endpoints
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_list_categories(client: AsyncClient):
    """GET /categories returns distinct categories sorted alphabetically."""
    _, token = await _register(client)
    await _create_protocol(client, token, name="A", category="Western Blot")
    await _create_protocol(client, token, name="B", category="PCR")
    await _create_protocol(client, token, name="C", category="Western Blot")

    r = await client.get(f"{PROTO}/categories", headers=await _auth(token))
    assert r.status_code == 200
    cats = r.json()
    assert cats == sorted(cats)
    assert "Western Blot" in cats
    assert "PCR" in cats
    assert cats.count("Western Blot") == 1  # deduplicated


@pytest.mark.asyncio
async def test_list_tags(client: AsyncClient):
    """GET /tags returns distinct tags."""
    _, token = await _register(client)
    await _create_protocol(client, token, name="A", tags=["pcr", "dna"])
    await _create_protocol(client, token, name="B", tags=["wb", "pcr"])

    r = await client.get(f"{PROTO}/tags", headers=await _auth(token))
    assert r.status_code == 200
    tags = r.json()
    assert "pcr" in tags
    assert tags.count("pcr") == 1  # deduplicated


# ══════════════════════════════════════════════════════════════════════════════
# Bulk import
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_bulk_import_protocols(client: AsyncClient):
    """POST /import creates multiple protocols, reports errors for invalid rows."""
    _, token = await _register(client)

    r = await client.post(f"{PROTO}/import", json=[
        {"name": "Proto A", "category": "PCR"},
        {"name": "Proto B", "category": "ELISA"},
        {"name": "  ", "category": "Western Blot"},  # blank name → error
    ], headers=await _auth(token))

    assert r.status_code == 201
    result = r.json()
    assert result["imported"] == 2
    assert result["skipped"] == 1
    assert len(result["errors"]) == 1

    # Verify protocols appear in list
    r_list = await client.get(PROTO, headers=await _auth(token))
    assert r_list.json()["total"] == 2


# ══════════════════════════════════════════════════════════════════════════════
# Team isolation
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_team_isolation(client: AsyncClient):
    """User B cannot read or modify User A's protocols."""
    _, token_a = await _register(client, email="alice@lab.be")
    _, token_b = await _register(client, email="bob@lab.be")

    proto = await _create_protocol(client, token_a)

    # B cannot see A's protocol
    r_list = await client.get(PROTO, headers=await _auth(token_b))
    assert r_list.json()["total"] == 0

    # B gets 404 on direct GET
    r_get = await client.get(f"{PROTO}/{proto['id']}", headers=await _auth(token_b))
    assert r_get.status_code == 404

    # B cannot delete A's protocol
    r_del = await client.delete(f"{PROTO}/{proto['id']}", headers=await _auth(token_b))
    assert r_del.status_code == 404
