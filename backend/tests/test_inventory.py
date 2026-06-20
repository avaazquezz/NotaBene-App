"""
Branch 7 — Inventory + Orders tests (>= 10 tests).

Tests follow the pattern from test_auth.py: use `client` fixture from
conftest.py which provides a clean DB per test.
"""
from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient

BASE = "/api"
STOCK = f"{BASE}/inventory"
ORDERS = f"{BASE}/orders"


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _register(client: AsyncClient, email: str = "alice@lab.be") -> tuple[dict, str]:
    """Register user and create a team. Returns (user_data, access_token)."""
    r = await client.post(f"{BASE}/auth/register", json={
        "email": email,
        "password": "secret123",
        "name": "Alice",
        "role": "Chercheur",
    })
    data = r.json()
    token = data["access_token"]
    tr = await client.post(f"{BASE}/teams", json={"name": "Test Lab"},
                           headers={"Authorization": f"Bearer {token}"})
    if tr.status_code == 201:
        data["invite_code"] = tr.json().get("invite_code")
    return data, token


async def _create_item(client: AsyncClient, token: str, **overrides) -> dict:
    """Create an inventory item, return the response dict."""
    payload = {
        "name": "Anticorps Anti-GFP",
        "category": "Anticorps",
        "supplier": "Abcam",
        "reference": "AB12345",
        "quantity": 10,
        "unit": "\u00b5L",
        "threshold": 2,
        "location": "Freezer A",
        **overrides,
    }
    r = await client.post(
        STOCK,
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    return r.json()


# =============================================================================
# Inventory — CRUD
# =============================================================================

@pytest.mark.asyncio
async def test_inventory_create_success(client: AsyncClient):
    """Create an inventory item returns 201 with correct fields."""
    _, token = await _register(client)

    r = await client.post(
        STOCK,
        json={
            "name": "PBS 10x",
            "category": "Tampon",
            "supplier": "Sigma",
            "reference": "P4417",
            "quantity": 5,
            "unit": "L",
            "threshold": 1,
            "location": "\u00c9tag\u00e8re 2",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "PBS 10x"
    assert data["category"] == "Tampon"
    assert data["supplier"] == "Sigma"
    assert data["quantity"] == 5
    assert data["status"] == "Neuf"
    assert "id" in data


@pytest.mark.asyncio
async def test_inventory_list_paginated(client: AsyncClient):
    """GET /api/inventory returns paginated list filtered by team."""
    _, token = await _register(client)

    await _create_item(client, token, name="Item 1")
    await _create_item(client, token, name="Item 2")

    r = await client.get(
        STOCK,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_inventory_get_by_id(client: AsyncClient):
    """GET /api/inventory/{id} returns the item."""
    _, token = await _register(client)
    created = await _create_item(client, token)

    r = await client.get(
        f"{STOCK}/{created['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["name"] == created["name"]


@pytest.mark.asyncio
async def test_inventory_update(client: AsyncClient):
    """PATCH /api/inventory/{id} updates fields and recalculates status."""
    _, token = await _register(client)
    created = await _create_item(client, token)

    r = await client.patch(
        f"{STOCK}/{created['id']}",
        json={"quantity": 25, "location": "Freezer B"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["quantity"] == 25
    assert data["location"] == "Freezer B"


@pytest.mark.asyncio
async def test_inventory_delete(client: AsyncClient):
    """DELETE /api/inventory/{id} removes the item."""
    _, token = await _register(client)
    created = await _create_item(client, token)

    r = await client.delete(
        f"{STOCK}/{created['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 204

    r2 = await client.get(
        f"{STOCK}/{created['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 404


@pytest.mark.asyncio
async def test_inventory_status_auto_calculated_expired(client: AsyncClient):
    """Status = 'Expire' when date_expiry is in the past."""
    _, token = await _register(client)

    r = await client.post(
        STOCK,
        json={
            "name": "Re\u00e0ctif p\u00e9rim\u00e9",
            "quantity": 3,
            "date_expiry": "2020-01-01",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    assert r.json()["status"] == "Expir\u00e9"


@pytest.mark.asyncio
async def test_inventory_status_auto_calculated_near_expiry(client: AsyncClient):
    """Status = 'Proche p\u00e9remption' when date_expiry is within 14 days."""
    _, token = await _register(client)
    from datetime import date, timedelta

    near = (date.today() + timedelta(days=10)).isoformat()

    r = await client.post(
        STOCK,
        json={
            "name": "Pr\u00e8s de la fin",
            "quantity": 5,
            "date_expiry": near,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    assert r.json()["status"] == "Proche p\u00e9remption"


@pytest.mark.asyncio
async def test_inventory_status_auto_calculated_ouvert(client: AsyncClient):
    """Status = 'Ouvert' when date_ouverture is set (no expiry)."""
    _, token = await _register(client)

    r = await client.post(
        STOCK,
        json={
            "name": "Tube ouvert",
            "quantity": 2,
            "date_ouverture": "2025-06-01",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    assert r.json()["status"] == "Ouvert"


@pytest.mark.asyncio
async def test_inventory_add_lot(client: AsyncClient):
    """PATCH /api/inventory/{id}/add-lot increments quantity."""
    _, token = await _register(client)
    created = await _create_item(client, token)

    r = await client.patch(
        f"{STOCK}/{created['id']}/add-lot",
        json={
            "lot": "LOT-2025-06",
            "quantity_to_add": 5,
            "date_expiry": "2026-12-31",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["quantity"] == 15
    assert data["lot"] == "LOT-2025-06"
    assert data["date_expiry"] == "2026-12-31"


@pytest.mark.asyncio
async def test_inventory_search(client: AsyncClient):
    """GET /api/inventory?search= filters by name/supplier/reference."""
    _, token = await _register(client)
    await _create_item(client, token, name="PBS 10x")
    await _create_item(client, token, name="DMSO pur")

    r = await client.get(
        f"{STOCK}?search=PBS",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "PBS 10x"


@pytest.mark.asyncio
async def test_inventory_auth_required(client: AsyncClient):
    """401 when no token provided."""
    r = await client.get(STOCK)
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_inventory_wrong_team_isolation(client: AsyncClient):
    """A user in team A cannot see team B's items."""
    _, token_a = await _register(client, "alice@lab.be")
    await _create_item(client, token_a, name="Team A Item")

    r2 = await client.post(f"{BASE}/auth/register", json={
        "email": "bob@lab.be",
        "password": "secret123",
        "name": "Bob",
        "role": "Chercheur",
    })
    token_b = r2.json()["access_token"]

    r = await client.get(
        STOCK,
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert r.status_code == 200
    assert r.json()["total"] == 0


# =============================================================================
# Orders
# =============================================================================

@pytest.mark.asyncio
async def test_order_create_success(client: AsyncClient):
    """POST /api/orders creates an order."""
    _, token = await _register(client)

    r = await client.post(
        ORDERS,
        json={
            "product_name": "Kit ELISA IL-6",
            "supplier": "R&D Systems",
            "reference": "DY206",
            "quantity": 2,
            "unit": "kit",
            "status": "a_commander",
            "order_date": "2025-06-15",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    data = r.json()
    assert data["product_name"] == "Kit ELISA IL-6"
    assert data["status"] == "a_commander"


@pytest.mark.asyncio
async def test_order_list_paginated(client: AsyncClient):
    """GET /api/orders returns paginated list."""
    _, token = await _register(client)

    for i in range(3):
        await client.post(
            ORDERS,
            json={
                "product_name": f"Order {i}",
                "quantity": 1,
                "status": "a_commander",
            },
            headers={"Authorization": f"Bearer {token}"},
        )

    r = await client.get(
        ORDERS,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["total"] == 3


@pytest.mark.asyncio
async def test_order_update(client: AsyncClient):
    """PATCH /api/orders/{id} updates order fields."""
    _, token = await _register(client)

    r_create = await client.post(
        ORDERS,
        json={"product_name": "To Update", "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    order_id = r_create.json()["id"]

    r = await client.patch(
        f"{ORDERS}/{order_id}",
        json={"status": "en_cours", "urgency": "high"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "en_cours"
    assert r.json()["urgency"] == "high"


@pytest.mark.asyncio
async def test_order_delete(client: AsyncClient):
    """DELETE /api/orders/{id} removes the order."""
    _, token = await _register(client)

    r_create = await client.post(
        ORDERS,
        json={"product_name": "To Delete", "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    order_id = r_create.json()["id"]

    r = await client.delete(
        f"{ORDERS}/{order_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 204


@pytest.mark.asyncio
async def test_order_receive_updates_inventory(client: AsyncClient):
    """POST /api/orders/{id}/receive marks received + updates inventory qty."""
    _, token = await _register(client)

    item = await _create_item(client, token, name="Kit PCR", quantity=3)

    r_create = await client.post(
        ORDERS,
        json={
            "product_name": "Kit PCR",
            "inventory_id": item["id"],
            "quantity": 5,
            "status": "en_cours",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    order_id = r_create.json()["id"]

    r = await client.post(
        f"{ORDERS}/{order_id}/receive",
        json={"quantity": 5, "lot": "LOT-PR-25", "expiry": "2026-01-01", "location": "Freezer C"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "recu"
    assert r.json()["received_at"] is not None

    r_get = await client.get(
        f"{STOCK}/{item['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r_get.status_code == 200
    assert r_get.json()["quantity"] == 8
    assert r_get.json()["lot"] == "LOT-PR-25"


@pytest.mark.asyncio
async def test_import_inventory(client: AsyncClient):
    """POST /api/inventory/import bulk imports items."""
    _, token = await _register(client)

    r = await client.post(
        f"{STOCK}/import",
        json=[
            {"name": "Import-A", "category": "Anticorps", "supplier": "Abcam", "reference": "AB001", "quantity": 5},
            {"name": "Import-B", "category": "Tampon", "supplier": "Sigma", "reference": "S123", "quantity": 10},
        ],
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    data = r.json()
    assert data["imported"] == 2
    assert data["skipped_duplicates"] == 0


@pytest.mark.asyncio
async def test_import_inventory_duplicate(client: AsyncClient):
    """POST /api/inventory/import skips duplicates by name+supplier+reference."""
    _, token = await _register(client)

    await _create_item(client, token, name="DupItem", supplier="Sigma", reference="S999")

    r = await client.post(
        f"{STOCK}/import",
        json=[
            {"name": "DupItem", "supplier": "Sigma", "reference": "S999", "quantity": 5},
            {"name": "NewItem", "supplier": "Abcam", "reference": "ABX", "quantity": 3},
        ],
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    data = r.json()
    assert data["imported"] == 1
    assert data["skipped_duplicates"] == 1


@pytest.mark.asyncio
async def test_inventory_alerts(client: AsyncClient):
    """GET /api/inventory/alerts returns low stock items."""
    _, token = await _register(client)

    await _create_item(client, token, name="Low Stock", quantity=1, threshold=2)
    await _create_item(client, token, name="OK Stock", quantity=10)

    r = await client.get(
        f"{STOCK}/alerts",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    alerts = r.json()
    assert len(alerts) == 1
    assert alerts[0]["name"] == "Low Stock"
