"""
Admin Panel tests — covers all /api/admin/* routes.

Requires admin authentication for every endpoint.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.admin_audit_log import AdminAuditLog
from app.models.refresh_token import RefreshToken
from app.models.system_announcement import SystemAnnouncement
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User

ADMIN_BASE = "/api/admin"
ANNOUNCEMENTS_BASE = "/api/announcements"


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _create_user(db: AsyncSession, **kwargs) -> User:
    defaults = {
        "email": f"test_{uuid.uuid4().hex[:8]}@lab.be",
        "name": "Test User",
        "hashed_password": hash_password("secret123"),
        "role": "Chercheur",
        "is_admin": False,
        "is_active": True,
    }
    defaults.update(kwargs)
    user = User(**defaults)
    db.add(user)
    await db.commit()
    return user


async def _register_user(client: AsyncClient, email: str, name: str = "User", admin: bool = False) -> dict:
    """Register a user via the auth endpoint. Returns auth data."""
    r = await client.post("/api/auth/register", json={
        "email": email,
        "password": "secret123",
        "name": name,
        "role": "Chercheur",
    })
    assert r.status_code == 201, f"Register failed: {r.text}"
    data = r.json()
    if admin:
        # Make them admin in DB directly
        from app.core.database import async_session_factory
        async with async_session_factory() as session:
            from app.models.user import User
            result = await session.execute(select(User).where(User.id == data["user"]["id"]))
            u = result.scalar_one()
            u.is_admin = True
            await session.commit()
    return data


async def _login(client: AsyncClient, email: str) -> dict:
    r = await client.post("/api/auth/login", json={
        "email": email,
        "password": "secret123",
    })
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()


async def _admin_headers(client: AsyncClient, email: str = "superadmin@notabene.be") -> dict:
    """Register an admin user, return auth headers."""
    data = await _register_user(client, email, admin=True)
    return {"Authorization": f"Bearer {data['access_token']}"}


async def _user_headers(client: AsyncClient, email: str = "user@notabene.be") -> dict:
    data = await _register_user(client, email, admin=False)
    return {"Authorization": f"Bearer {data['access_token']}"}


async def _create_team(db: AsyncSession, name: str = "Test Team", plan: str = "free") -> Team:
    import string, random
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    team = Team(name=name, invite_code=code, plan=plan, is_active=True)
    db.add(team)
    await db.commit()
    return team


# ══════════════════════════════════════════════════════════════════════════════
# Auth / permission tests
# ══════════════════════════════════════════════════════════════════════════════

async def test_stats_requires_admin(client: AsyncClient):
    """Non-admin gets 403 on /api/admin/stats."""
    headers = await _user_headers(client)
    r = await client.get(f"{ADMIN_BASE}/stats", headers=headers)
    assert r.status_code == 403


async def test_users_requires_admin(client: AsyncClient):
    headers = await _user_headers(client)
    r = await client.get(f"{ADMIN_BASE}/users", headers=headers)
    assert r.status_code == 403


async def test_teams_requires_admin(client: AsyncClient):
    headers = await _user_headers(client)
    r = await client.get(f"{ADMIN_BASE}/teams", headers=headers)
    assert r.status_code == 403


async def test_system_requires_admin(client: AsyncClient):
    headers = await _user_headers(client)
    r = await client.get(f"{ADMIN_BASE}/system", headers=headers)
    assert r.status_code == 403


async def test_announcements_admin_requires_admin(client: AsyncClient):
    headers = await _user_headers(client)
    r = await client.get(f"{ADMIN_BASE}/announcements", headers=headers)
    assert r.status_code == 403


async def test_audit_log_requires_admin(client: AsyncClient):
    headers = await _user_headers(client)
    r = await client.get(f"{ADMIN_BASE}/audit-log", headers=headers)
    assert r.status_code == 403


# ══════════════════════════════════════════════════════════════════════════════
# Stats
# ══════════════════════════════════════════════════════════════════════════════

async def test_stats_endpoint(client: AsyncClient):
    """GET /api/admin/stats returns platform-wide stats."""
    headers = await _admin_headers(client)

    r = await client.get(f"{ADMIN_BASE}/stats", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "users" in data
    assert "teams" in data
    assert "experiments" in data
    assert "animals" in data
    assert "inventory" in data
    assert "storage" in data
    assert "active_sessions" in data
    assert "alerts_unresolved" in data
    assert "registrations_by_week" in data
    assert "experiments_by_week" in data
    assert isinstance(data["users"]["total"], int)


# ══════════════════════════════════════════════════════════════════════════════
# User CRUD
# ══════════════════════════════════════════════════════════════════════════════

async def test_list_users(client: AsyncClient):
    headers = await _admin_headers(client)
    r = await client.get(f"{ADMIN_BASE}/users", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1  # at least the admin user


async def test_list_users_search(client: AsyncClient):
    """Search filter works."""
    headers = await _admin_headers(client)
    # Create a user with a unique name
    await _register_user(client, "searchtarget@lab.be", "SearchTarget")

    r = await client.get(f"{ADMIN_BASE}/users?search=SearchTarget", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    names = [u["name"] for u in data["items"]]
    assert any("SearchTarget" in n for n in names)


async def test_list_users_filter_active(client: AsyncClient):
    """is_active filter works."""
    headers = await _admin_headers(client)
    r = await client.get(f"{ADMIN_BASE}/users?is_active=true", headers=headers)
    assert r.status_code == 200
    for u in r.json()["items"]:
        assert u["is_active"] is True


async def test_list_users_filter_has_team(client: AsyncClient):
    """has_team filter works."""
    headers = await _admin_headers(client)
    r = await client.get(f"{ADMIN_BASE}/users?has_team=false", headers=headers)
    assert r.status_code == 200
    for u in r.json()["items"]:
        assert u["team_id"] is None


async def test_get_user_detail(client: AsyncClient):
    headers = await _admin_headers(client)
    # Get list to find the admin user
    r = await client.get(f"{ADMIN_BASE}/users", headers=headers)
    users = r.json()["items"]
    assert len(users) >= 1
    user_id = users[0]["id"]

    r2 = await client.get(f"{ADMIN_BASE}/users/{user_id}", headers=headers)
    assert r2.status_code == 200
    data = r2.json()
    assert data["id"] == user_id
    assert "experiments_count" in data
    assert "animals_count" in data
    assert "inventory_items_count" in data


async def test_update_user_suspend(client: AsyncClient):
    """Suspend a user (is_active=false)."""
    headers = await _admin_headers(client)
    # Create a regular user
    user_data = await _register_user(client, "victim@lab.be", "Victim")
    user_id = user_data["user"]["id"]

    # Suspend
    r = await client.patch(
        f"{ADMIN_BASE}/users/{user_id}",
        json={"is_active": False},
        headers=headers,
    )
    assert r.status_code == 200
    assert r.json()["is_active"] is False

    # Verify login fails
    r2 = await client.post("/api/auth/login", json={
        "email": "victim@lab.be", "password": "secret123",
    })
    assert r2.status_code == 401 or r2.status_code == 403


async def test_update_user_reactivate(client: AsyncClient):
    """Reactivate a suspended user."""
    headers = await _admin_headers(client)
    user_data = await _register_user(client, "react@lab.be", "React")
    user_id = user_data["user"]["id"]

    # Suspend first
    await client.patch(f"{ADMIN_BASE}/users/{user_id}", json={"is_active": False}, headers=headers)

    # Reactivate
    r = await client.patch(f"{ADMIN_BASE}/users/{user_id}", json={"is_active": True}, headers=headers)
    assert r.status_code == 200
    assert r.json()["is_active"] is True


async def test_delete_user_preview(client: AsyncClient):
    """DELETE without ?confirm=true returns preview."""
    headers = await _admin_headers(client)
    user_data = await _register_user(client, "deletepreview@lab.be", "Preview")
    user_id = user_data["user"]["id"]

    r = await client.delete(f"{ADMIN_BASE}/users/{user_id}", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["preview"] is True
    assert "data_to_delete" in data


async def test_delete_user_confirm(client: AsyncClient):
    """DELETE with ?confirm=true does GDPR wipe."""
    headers = await _admin_headers(client)
    user_data = await _register_user(client, "deleteconfirm@lab.be", "Confirm")
    user_id = user_data["user"]["id"]

    r = await client.delete(f"{ADMIN_BASE}/users/{user_id}?confirm=true", headers=headers)
    assert r.status_code == 200
    assert "supprimé" in r.json()["detail"]

    # Verify user is gone
    r2 = await client.get(f"{ADMIN_BASE}/users/{user_id}", headers=headers)
    assert r2.status_code == 404


async def test_delete_self_forbidden(client: AsyncClient):
    """Admin cannot delete themselves."""
    headers = await _admin_headers(client)
    me = await client.get("/api/auth/me", headers=headers)
    user_id = me.json()["id"]

    r = await client.delete(f"{ADMIN_BASE}/users/{user_id}?confirm=true", headers=headers)
    assert r.status_code == 400


async def test_force_logout(client: AsyncClient, db: AsyncSession):
    """Force logout clears all refresh tokens."""
    headers = await _admin_headers(client)
    user_data = await _register_user(client, "logouttest@lab.be", "LogoutTest")
    user_id = uuid.UUID(user_data["user"]["id"])

    # Create a refresh token for the user
    token = RefreshToken(
        user_id=user_id,
        jti=str(uuid.uuid4()),
        token=str(uuid.uuid4().hex),
        expires_at=datetime(2027, 1, 1),
    )
    db.add(token)
    await db.commit()

    r = await client.post(f"{ADMIN_BASE}/users/{user_id}/force-logout", headers=headers)
    assert r.status_code == 200
    assert "Session terminée" in r.json()["detail"]


async def test_impersonate(client: AsyncClient):
    """Impersonate returns a short-lived access token."""
    headers = await _admin_headers(client)
    user_data = await _register_user(client, "impersontest@lab.be", "ImpersonTarget")
    user_id = user_data["user"]["id"]

    r = await client.post(f"{ADMIN_BASE}/users/{user_id}/impersonate", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data["user"]["id"] == user_id


# ══════════════════════════════════════════════════════════════════════════════
# Team CRUD
# ══════════════════════════════════════════════════════════════════════════════

async def test_list_teams(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    await _create_team(db, "Team One")
    await _create_team(db, "Team Two")
    await db.commit()

    r = await client.get(f"{ADMIN_BASE}/teams", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 2


async def test_list_teams_search(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    await _create_team(db, "UniqueSearchName")
    await db.commit()

    r = await client.get(f"{ADMIN_BASE}/teams?search=UniqueSearchName", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    assert any("UniqueSearchName" in t["name"] for t in data["items"])


async def test_get_team_detail(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    team = await _create_team(db, "DetailTeam")
    await db.commit()

    r = await client.get(f"{ADMIN_BASE}/teams/{team.id}", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "DetailTeam"
    assert "members" in data
    assert "experiment_count" in data


async def test_update_team(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    team = await _create_team(db, "UpdateTeam")
    await db.commit()

    r = await client.patch(
        f"{ADMIN_BASE}/teams/{team.id}",
        json={"plan": "pro", "name": "UpdatedTeam"},
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["plan"] == "pro"
    assert data["name"] == "UpdatedTeam"


async def test_suspend_team(client: AsyncClient, db: AsyncSession):
    """Deactivating a team sets is_active=false."""
    headers = await _admin_headers(client)
    team = await _create_team(db, "SuspendTeam")
    await db.commit()

    r = await client.patch(
        f"{ADMIN_BASE}/teams/{team.id}",
        json={"is_active": False},
        headers=headers,
    )
    assert r.status_code == 200
    assert r.json()["is_active"] is False


async def test_delete_team_preview(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    team = await _create_team(db, "PreviewDelete")
    await db.commit()

    r = await client.delete(f"{ADMIN_BASE}/teams/{team.id}", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["preview"] is True


async def test_delete_team_confirm(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    team = await _create_team(db, "ConfirmDelete")
    await db.commit()

    r = await client.delete(f"{ADMIN_BASE}/teams/{team.id}?confirm=true", headers=headers)
    assert r.status_code == 200
    assert "supprimé" in r.json()["detail"]

    r2 = await client.get(f"{ADMIN_BASE}/teams/{team.id}", headers=headers)
    assert r2.status_code == 404


async def test_regenerate_invite_code(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    team = await _create_team(db, "RegenCode")
    old_code = team.invite_code
    await db.commit()

    r = await client.post(f"{ADMIN_BASE}/teams/{team.id}/regenerate-code", headers=headers)
    assert r.status_code == 200
    new_code = r.json()["invite_code"]
    assert new_code != old_code
    assert len(new_code) == 6


async def test_add_user_to_team(client: AsyncClient, db: AsyncSession):
    headers = await _admin_headers(client)
    team = await _create_team(db, "AddUserTeam")
    user = await _create_user(db, email="addme@lab.be", name="AddMe")
    await db.commit()

    r = await client.post(
        f"{ADMIN_BASE}/teams/{team.id}/add-user",
        json={"user_id": str(user.id)},
        headers=headers,
    )
    assert r.status_code == 200
    assert "ajouté" in r.json()["detail"]

    # Verify user now has a team
    r2 = await client.get(f"{ADMIN_BASE}/users/{user.id}", headers=headers)
    assert r2.json()["team_id"] == str(team.id)


# ══════════════════════════════════════════════════════════════════════════════
# System health
# ══════════════════════════════════════════════════════════════════════════════

async def test_system_health(client: AsyncClient):
    headers = await _admin_headers(client)
    r = await client.get(f"{ADMIN_BASE}/system", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "services" in data
    assert "alert_engine" in data
    assert "ws_connections" in data
    assert "refresh_tokens_count" in data
    assert "sentry_dsn_configured" in data


async def test_trigger_alert_engine(client: AsyncClient):
    headers = await _admin_headers(client)
    r = await client.post(f"{ADMIN_BASE}/system/trigger-alert-engine", headers=headers)
    assert r.status_code == 202
    assert r.json()["status"] == "triggered"


async def test_storage_breakdown(client: AsyncClient):
    headers = await _admin_headers(client)
    r = await client.get(f"{ADMIN_BASE}/system/storage-breakdown", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)


# ══════════════════════════════════════════════════════════════════════════════
# Announcements CRUD
# ══════════════════════════════════════════════════════════════════════════════

async def test_create_announcement(client: AsyncClient):
    headers = await _admin_headers(client)
    r = await client.post(
        f"{ADMIN_BASE}/announcements",
        json={"title": "Test Announcement", "message": "Hello world", "level": "info"},
        headers=headers,
    )
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "Test Announcement"
    assert data["level"] == "info"
    assert data["is_active"] is True


async def test_list_announcements(client: AsyncClient):
    headers = await _admin_headers(client)
    # Create one first
    await client.post(
        f"{ADMIN_BASE}/announcements",
        json={"title": "A1", "message": "M1"},
        headers=headers,
    )
    r = await client.get(f"{ADMIN_BASE}/announcements", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1


async def test_update_announcement(client: AsyncClient):
    headers = await _admin_headers(client)
    r_create = await client.post(
        f"{ADMIN_BASE}/announcements",
        json={"title": "Update Me", "message": "Original"},
        headers=headers,
    )
    ann_id = r_create.json()["id"]

    r = await client.patch(
        f"{ADMIN_BASE}/announcements/{ann_id}",
        json={"title": "Updated Title", "is_active": False},
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["title"] == "Updated Title"
    assert data["is_active"] is False


async def test_delete_announcement(client: AsyncClient):
    headers = await _admin_headers(client)
    r_create = await client.post(
        f"{ADMIN_BASE}/announcements",
        json={"title": "Delete Me", "message": "Bye"},
        headers=headers,
    )
    ann_id = r_create.json()["id"]

    r = await client.delete(f"{ADMIN_BASE}/announcements/{ann_id}", headers=headers)
    assert r.status_code == 204

    # Verify gone
    r2 = await client.get(f"{ADMIN_BASE}/announcements", headers=headers)
    ids = [a["id"] for a in r2.json()["items"]]
    assert ann_id not in ids


async def test_public_active_announcements(client: AsyncClient):
    """GET /api/announcements/active returns filtered announcements for regular users."""
    admin_headers = await _admin_headers(client)

    # Create an announcement targeting no teams (everyone)
    await client.post(
        f"{ADMIN_BASE}/announcements",
        json={"title": "Public Announcement", "message": "For everyone", "level": "info", "is_active": True},
        headers=admin_headers,
    )

    # Regular user fetches active announcements
    user_headers = await _user_headers(client)
    r = await client.get(f"{ANNOUNCEMENTS_BASE}/active", headers=user_headers)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert any(a["title"] == "Public Announcement" for a in data)


# ══════════════════════════════════════════════════════════════════════════════
# Audit log (read-only)
# ══════════════════════════════════════════════════════════════════════════════

async def test_audit_log_captures_actions(client: AsyncClient, db: AsyncSession):
    """Audit log captures admin actions."""
    headers = await _admin_headers(client)

    # Perform an action that writes to audit log
    user_data = await _register_user(client, "audittest@lab.be", "AuditUser")
    user_id = user_data["user"]["id"]

    await client.patch(
        f"{ADMIN_BASE}/users/{user_id}",
        json={"name": "AuditUserRenamed"},
        headers=headers,
    )

    r = await client.get(f"{ADMIN_BASE}/audit-log", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    actions = [a["action"] for a in data["items"]]
    assert "update_user" in actions


async def test_audit_log_filters(client: AsyncClient):
    """Audit log filter by action works."""
    headers = await _admin_headers(client)

    r = await client.get(f"{ADMIN_BASE}/audit-log?action=update_user", headers=headers)
    assert r.status_code == 200
    for item in r.json()["items"]:
        assert item["action"] == "update_user"


async def test_audit_log_is_readonly(client: AsyncClient):
    """No DELETE endpoint for audit log."""
    headers = await _admin_headers(client)
    fake_id = uuid.uuid4()
    r = await client.delete(f"{ADMIN_BASE}/audit-log/{fake_id}", headers=headers)
    assert r.status_code in (404, 405)  # Not found or method not allowed
