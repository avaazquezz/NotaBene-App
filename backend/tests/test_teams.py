"""
Branch 4 — Teams tests (14 tests).

Covers: create, join, my team, kick, leave, disband, permissions, access grants.
"""
from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient

from app.core.security import hash_password
from app.models.user import User

BASE = "/api/teams"


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _register(client: AsyncClient, email: str = "alice@lab.be", name: str = "Alice") -> dict:
    r = await client.post("/api/auth/register", json={
        "email": email,
        "password": "secret123",
        "name": name,
        "role": "Chercheur",
    })
    assert r.status_code == 201, f"Register failed: {r.text}"
    return r.json()


async def _login(client: AsyncClient, email: str, password: str = "secret123") -> dict:
    r = await client.post("/api/auth/login", json={
        "email": email,
        "password": password,
    })
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()


async def _create_team(client: AsyncClient, token: str, name: str = "Lab Génétique") -> dict:
    r = await client.post(
        BASE,
        json={"name": name},
        headers={"Authorization": f"Bearer {token}"},
    )
    return r.json()


async def _get_headers(client: AsyncClient, email: str, password: str = "secret123") -> dict:
    data = await _login(client, email, password)
    return {"Authorization": f"Bearer {data['access_token']}"}


# ── Create Team ───────────────────────────────────────────────────────────────

async def test_create_team_success(client: AsyncClient):
    """Create a team → returns the team with a 6-char invite code."""
    data = await _register(client, "pi@lab.be", "Dr. Martin")
    token = data["access_token"]

    r = await client.post(
        BASE,
        json={"name": "Lab Neurosciences"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    team = r.json()
    assert team["name"] == "Lab Neurosciences"
    assert "invite_code" in team
    assert len(team["invite_code"]) == 6
    assert team["invite_code"].isupper()
    assert team["invite_code"].isalnum()
    assert team["created_by"] == data["user"]["id"]
    assert team["is_active"] is True
    assert team["plan"] == "free"


async def test_create_team_already_in_team(client: AsyncClient):
    """User already in a team → 409 Conflict."""
    data = await _register(client, "busy@lab.be", "Busy Bee")
    token = data["access_token"]

    # First creation succeeds
    r1 = await client.post(
        BASE,
        json={"name": "Team One"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r1.status_code == 201

    # Second creation fails
    r2 = await client.post(
        BASE,
        json={"name": "Team Two"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 409
    assert "déjà" in r2.json()["detail"]


async def test_create_team_empty_name(client: AsyncClient):
    """Empty team name → validation error."""
    data = await _register(client, "noname@lab.be", "No Name")
    token = data["access_token"]

    r = await client.post(
        BASE,
        json={"name": "   "},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 400


# ── Join Team ─────────────────────────────────────────────────────────────────

async def test_join_team_success(client: AsyncClient):
    """Join a team with a valid invite code → 200 + team details."""
    # Creator registers and creates a team
    creator_data = await _register(client, "creator@lab.be", "Creator")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Lab Bio")
    invite_code = team["invite_code"]

    # Joiner registers
    joiner_data = await _register(client, "joiner@lab.be", "Joiner")
    joiner_token = joiner_data["access_token"]

    r = await client.post(
        f"{BASE}/join",
        json={"invite_code": invite_code},
        headers={"Authorization": f"Bearer {joiner_token}"},
    )
    assert r.status_code == 200
    joined = r.json()
    assert joined["id"] == team["id"]
    assert joined["name"] == "Lab Bio"

    # Verify the joiner's team_id was set
    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {joiner_token}"})
    assert me.json()["team_id"] == team["id"]

    # Verify team now has 2 members
    my_team = await client.get(
        f"{BASE}/me",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert my_team.status_code == 200
    assert len(my_team.json()["members"]) == 2


async def test_join_team_invalid_code(client: AsyncClient):
    """Join with a non-existent invite code → 404."""
    data = await _register(client, "lost@lab.be", "Lost")
    token = data["access_token"]

    r = await client.post(
        f"{BASE}/join",
        json={"invite_code": "ZZZZZZ"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 404
    assert "invalide" in r.json()["detail"].lower()


async def test_join_team_already_member(client: AsyncClient):
    """Cannot join a team you already belong to."""
    data = await _register(client, "double@lab.be", "Double")
    token = data["access_token"]
    team = await _create_team(client, token, "Team Double")

    # Already a member (the creator)
    r = await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 409
    assert "déjà" in r.json()["detail"]


# ── My Team ───────────────────────────────────────────────────────────────────

async def test_get_my_team(client: AsyncClient):
    """GET /my returns team + members list with permissions."""
    data = await _register(client, "lead@lab.be", "Lead")
    token = data["access_token"]
    await _create_team(client, token, "Team Lead")

    r = await client.get(
        f"{BASE}/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    body = r.json()
    assert "team" in body
    assert "members" in body
    assert body["team"]["name"] == "Team Lead"
    assert len(body["members"]) == 1
    member = body["members"][0]
    assert member["name"] == "Lead"
    assert member["email"] == "lead@lab.be"
    assert member["permissions"] == {
        "experiments": True, "inventory": True, "animals": True,
        "protocols": True, "alerts": True,
    }


async def test_get_my_team_no_team(client: AsyncClient):
    """User without a team → 404."""
    data = await _register(client, "lonely@lab.be", "Lonely")
    token = data["access_token"]

    r = await client.get(
        f"{BASE}/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 404
    assert "aucune" in r.json()["detail"].lower()


# ── Kick Member ───────────────────────────────────────────────────────────────

async def test_kick_member_success(client: AsyncClient):
    """Creator kicks a member → member removed, team_id nulled."""
    # Setup: creator creates team, joiner joins
    creator_data = await _register(client, "boss@lab.be", "Boss")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Corp")

    joiner_data = await _register(client, "worker@lab.be", "Worker")
    joiner_token = joiner_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {joiner_token}"},
    )

    # Kick the joiner
    joiner_id = joiner_data["user"]["id"]
    r = await client.delete(
        f"{BASE}/members/{joiner_id}",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert r.status_code == 200
    assert "retiré" in r.json()["detail"]

    # Verify team now has 1 member
    my_team = await client.get(
        f"{BASE}/me",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert len(my_team.json()["members"]) == 1


async def test_kick_member_not_creator(client: AsyncClient):
    """Non-creator cannot kick members → 403."""
    creator_data = await _register(client, "pi1@lab.be", "PI")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Lab")

    joiner_data = await _register(client, "student@lab.be", "Student")
    joiner_token = joiner_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {joiner_token}"},
    )

    # Student tries to kick the PI
    creator_id = creator_data["user"]["id"]
    r = await client.delete(
        f"{BASE}/members/{creator_id}",
        headers={"Authorization": f"Bearer {joiner_token}"},
    )
    assert r.status_code == 403
    assert "créateur" in r.json()["detail"].lower()


async def test_kick_self(client: AsyncClient):
    """Creator cannot kick themselves → 400 validation error."""
    data = await _register(client, "solo@lab.be", "Solo")
    token = data["access_token"]
    await _create_team(client, token, "Solo Lab")

    user_id = data["user"]["id"]
    r = await client.delete(
        f"{BASE}/members/{user_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 400
    assert "retirer" in r.json()["detail"].lower()


# ── Leave Team ────────────────────────────────────────────────────────────────

async def test_leave_team_success(client: AsyncClient):
    """Non-creator leaves team → team_id nulled."""
    creator_data = await _register(client, "prof@lab.be", "Prof")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Uni Lab")

    joiner_data = await _register(client, "postdoc@lab.be", "Postdoc")
    joiner_token = joiner_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {joiner_token}"},
    )

    r = await client.post(
        f"{BASE}/leave",
        headers={"Authorization": f"Bearer {joiner_token}"},
    )
    assert r.status_code == 200
    assert "quitté" in r.json()["detail"]

    # Verify team now has 1 member
    my_team = await client.get(
        f"{BASE}/me",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert len(my_team.json()["members"]) == 1


async def test_creator_cannot_leave(client: AsyncClient):
    """Creator must disband, not leave → 409."""
    data = await _register(client, "owner@lab.be", "Owner")
    token = data["access_token"]
    await _create_team(client, token, "Owner Lab")

    r = await client.post(
        f"{BASE}/leave",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 409
    assert "dissolution" in r.json()["detail"].lower()


# ── Disband Team ──────────────────────────────────────────────────────────────

async def test_disband_team_success(client: AsyncClient):
    """Creator disbands → all members lose team_id, team deleted, team_members deleted."""
    creator_data = await _register(client, "admin@lab.be", "Admin")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Disbandable")

    # Add a member
    joiner_data = await _register(client, "temp@lab.be", "Temp")
    joiner_token = joiner_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {joiner_token}"},
    )

    r = await client.delete(
        BASE,
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert r.status_code == 200
    assert "dissoute" in r.json()["detail"]

    # Both users should now have team_id = None
    for tok in [creator_token, joiner_token]:
        me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"})
        assert me.json()["team_id"] is None

    # My team should now 404 for creator
    r2 = await client.get(
        f"{BASE}/me",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert r2.status_code == 404


# ── Permissions ───────────────────────────────────────────────────────────────

async def test_update_permissions(client: AsyncClient):
    """Creator updates a member's per-module permissions."""
    creator_data = await _register(client, "master@lab.be", "Master")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Perm Lab")

    joiner_data = await _register(client, "apprentice@lab.be", "Apprentice")
    joiner_token = joiner_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {joiner_token}"},
    )

    joiner_id = joiner_data["user"]["id"]
    new_perms = {
        "experiments": False,
        "inventory": True,
        "animals": False,
        "protocols": True,
        "alerts": False,
    }
    r = await client.patch(
        f"{BASE}/members/{joiner_id}/permissions",
        json={"permissions": new_perms},
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert r.status_code == 200
    assert "mises à jour" in r.json()["detail"]
    assert r.json()["permissions"] == new_perms

    # Verify via GET /my
    my_team = await client.get(
        f"{BASE}/me",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    members = my_team.json()["members"]
    apprentice = [m for m in members if m["id"] == joiner_id][0]
    assert apprentice["permissions"] == new_perms


# ── Access Grants ─────────────────────────────────────────────────────────────

async def test_access_grants_flow(client: AsyncClient):
    """Full access grants lifecycle: read, grant, revoke, notebook access."""
    # Setup: creator (PI) + two members
    creator_data = await _register(client, "head@lab.be", "Head PI")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Grant Lab")

    member1_data = await _register(client, "alice.grant@lab.be", "Alice Grant")
    member1_token = member1_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {member1_token}"},
    )

    member2_data = await _register(client, "bob.grant@lab.be", "Bob Grant")
    member2_token = member2_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {member2_token}"},
    )

    # Initial grants should be empty
    r = await client.get(
        f"{BASE}/access-grants",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert r.status_code == 200
    assert r.json()["access_grants"] == {}

    # PI grants Alice access to Bob's notebook
    alice_id = member1_data["user"]["id"]
    bob_id = member2_data["user"]["id"]

    r = await client.patch(
        f"{BASE}/access-grants",
        json={"viewer_id": alice_id, "owner_id": bob_id, "granted": True},
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert r.status_code == 200
    grants = r.json()["access_grants"]
    assert bob_id in grants.get(alice_id, [])

    # PI can always view any member's notebook
    r = await client.get(
        f"{BASE}/members/{bob_id}/notebook",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    assert r.status_code == 200
    assert "experiments" in r.json()
    assert "animals" in r.json()

    # Alice can view Bob's notebook (granted)
    r = await client.get(
        f"{BASE}/members/{bob_id}/notebook",
        headers={"Authorization": f"Bearer {member1_token}"},
    )
    assert r.status_code == 200

    # Bob CANNOT view Alice's notebook (no grant)
    r = await client.get(
        f"{BASE}/members/{alice_id}/notebook",
        headers={"Authorization": f"Bearer {member2_token}"},
    )
    assert r.status_code == 403


async def test_revoke_one_grant_keeps_others(client: AsyncClient):
    """Revoking viewer→owner_A leaves viewer→owner_B intact in the same viewer entry."""
    # Setup: creator + 3 members
    creator_data = await _register(client, "pi3@lab.be", "PI Three")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "MultiGrant Lab")

    viewer_data = await _register(client, "alice.viewer@lab.be", "Alice Viewer")
    viewer_token = viewer_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {viewer_token}"},
    )

    owner1_data = await _register(client, "bob.owner1@lab.be", "Bob Owner1")
    owner1_token = owner1_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {owner1_token}"},
    )

    owner2_data = await _register(client, "charlie.owner2@lab.be", "Charlie Owner2")
    owner2_token = owner2_data["access_token"]
    await client.post(
        f"{BASE}/join",
        json={"invite_code": team["invite_code"]},
        headers={"Authorization": f"Bearer {owner2_token}"},
    )

    viewer_id = viewer_data["user"]["id"]
    owner1_id = owner1_data["user"]["id"]
    owner2_id = owner2_data["user"]["id"]

    # Grant Alice access to both Bob and Charlie
    await client.patch(
        f"{BASE}/access-grants",
        json={"viewer_id": viewer_id, "owner_id": owner1_id, "granted": True},
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    await client.patch(
        f"{BASE}/access-grants",
        json={"viewer_id": viewer_id, "owner_id": owner2_id, "granted": True},
        headers={"Authorization": f"Bearer {creator_token}"},
    )

    # Verify both grants exist
    r = await client.get(
        f"{BASE}/access-grants",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    grants = r.json()["access_grants"]
    assert owner1_id in grants.get(viewer_id, [])
    assert owner2_id in grants.get(viewer_id, [])

    # Revoke only Alice→Bob
    await client.patch(
        f"{BASE}/access-grants",
        json={"viewer_id": viewer_id, "owner_id": owner1_id, "granted": False},
        headers={"Authorization": f"Bearer {creator_token}"},
    )

    # Verify Alice→Charlie still exists
    r = await client.get(
        f"{BASE}/access-grants",
        headers={"Authorization": f"Bearer {creator_token}"},
    )
    grants_after = r.json()["access_grants"]
    assert owner1_id not in grants_after.get(viewer_id, []), \
        "Alice→Bob should have been revoked"
    assert owner2_id in grants_after.get(viewer_id, []), \
        "Alice→Charlie should still exist (was not revoked)"

    # Functional check: Alice can still view Charlie's notebook
    r = await client.get(
        f"{BASE}/members/{owner2_id}/notebook",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert r.status_code == 200


# ── Edge cases ────────────────────────────────────────────────────────────────

async def test_invite_code_case_insensitive(client: AsyncClient):
    """Invite codes are case-insensitive (uppercased before lookup)."""
    creator_data = await _register(client, "upper@lab.be", "Upper")
    creator_token = creator_data["access_token"]
    team = await _create_team(client, creator_token, "Case Lab")
    invite_lower = team["invite_code"].lower()

    joiner_data = await _register(client, "lower@lab.be", "Lower")
    joiner_token = joiner_data["access_token"]

    r = await client.post(
        f"{BASE}/join",
        json={"invite_code": invite_lower},
        headers={"Authorization": f"Bearer {joiner_token}"},
    )
    assert r.status_code == 200
    assert r.json()["id"] == team["id"]


async def test_unauthorized_access(client: AsyncClient):
    """All team endpoints require authentication."""
    endpoints = [
        ("POST", BASE, {"name": "test"}),
        ("POST", f"{BASE}/join", {"invite_code": "ABC123"}),
        ("GET", f"{BASE}/me", None),
        ("DELETE", f"{BASE}/members/{uuid.uuid4()}", None),
        ("POST", f"{BASE}/leave", None),
        ("DELETE", BASE, None),
        ("GET", f"{BASE}/access-grants", None),
        ("PATCH", f"{BASE}/access-grants", {"viewer_id": str(uuid.uuid4()), "owner_id": str(uuid.uuid4()), "granted": True}),
        ("PATCH", f"{BASE}/members/{uuid.uuid4()}/permissions", {"permissions": {}}),
        ("GET", f"{BASE}/members/{uuid.uuid4()}/notebook", None),
    ]

    for method, path, payload in endpoints:
        if payload is not None:
            if method == "POST":
                r = await client.post(path, json=payload)
            elif method == "GET":
                r = await client.get(path, json=payload)
            elif method == "DELETE":
                r = await client.delete(path, json=payload)
            elif method == "PATCH":
                r = await client.patch(path, json=payload)
        else:
            if method == "POST":
                r = await client.post(path)
            elif method == "GET":
                r = await client.get(path)
            elif method == "DELETE":
                r = await client.delete(path)
            elif method == "PATCH":
                r = await client.patch(path)

        assert r.status_code in (401, 403), f"{method} {path} should require auth, got {r.status_code}"
