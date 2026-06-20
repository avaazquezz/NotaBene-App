"""
Database queries for teams, team members, and access grants.

Branch 4 — Teams: all DB queries live here; routes are kept thin.
"""
from __future__ import annotations

import secrets
import string
import random
import uuid

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm import selectinload

from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User

# ── Default permissions for a new team member ─────────────────────────────────
_DEFAULT_PERMISSIONS = {
    "experiments": True,
    "inventory": True,
    "animals": True,
    "protocols": True,
    "alerts": True,
}

_CREATOR_PERMISSIONS = {
    "experiments": True,
    "inventory": True,
    "animals": True,
    "protocols": True,
    "alerts": True,
}


def _generate_invite_code() -> str:
    """Return a 6-character uppercase alphanumeric invite code."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))


class TeamRepository:
    """Thin data-access layer for Team and TeamMember records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ── Team CRUD ─────────────────────────────────────────────────────────

    async def create_team(self, name: str, creator_id: uuid.UUID) -> Team:
        """Create a new team, add the creator as a member with full permissions.

        Returns the ORM Team object (already flushed, but caller must commit).
        """
        code = _generate_invite_code()

        # Ensure code uniqueness
        while await self._invite_code_exists(code):
            code = _generate_invite_code()

        team = Team(
            name=name,
            invite_code=code,
            created_by=creator_id,
        )
        self.db.add(team)
        await self.db.flush()  # populate team.id

        # Add creator as team member with full permissions
        member = TeamMember(
            team_id=team.id,
            user_id=creator_id,
            permissions=_CREATOR_PERMISSIONS,
        )
        self.db.add(member)

        # Set the user's team_id
        user = await self.db.get(User, creator_id)
        if user is not None:
            user.team_id = team.id
            self.db.add(user)

        await self.db.flush()
        return team

    async def get_team_by_id(self, team_id: uuid.UUID) -> Team | None:
        return await self.db.get(Team, team_id)

    async def get_team_by_invite_code(self, code: str) -> Team | None:
        result = await self.db.execute(
            select(Team).where(Team.invite_code == code.upper())
        )
        return result.scalar_one_or_none()

    async def get_team_with_members(self, team_id: uuid.UUID):
        """Return (team, [users_with_permissions]).

        Uses selectinload to eagerly load related rows.
        """
        team = await self.db.get(Team, team_id)
        if team is None:
            return None, []

        # Fetch members joined with user details
        result = await self.db.execute(
            select(TeamMember, User)
            .join(User, TeamMember.user_id == User.id)
            .where(TeamMember.team_id == team_id)
        )
        members = []
        for tm, user in result:
            members.append({
                "user": user,
                "permissions": tm.permissions,
            })

        return team, members

    async def delete_team(self, team_id: uuid.UUID) -> bool:
        """Disband a team: NULL all members' team_id, delete team_members, delete team."""
        team = await self.db.get(Team, team_id)
        if team is None:
            return False

        # NULL out team_id on all members
        await self.db.execute(
            update(User)
            .where(User.team_id == team_id)
            .values(team_id=None)
        )

        # Delete team_members rows
        await self.db.execute(
            delete(TeamMember).where(TeamMember.team_id == team_id)
        )

        # Delete the team
        await self.db.delete(team)
        await self.db.flush()
        return True

    # ── Member management ─────────────────────────────────────────────────

    async def add_member(self, team_id: uuid.UUID, user_id: uuid.UUID, permissions: dict | None = None) -> TeamMember:
        """Add a user to the team and update their team_id."""
        perms = permissions if permissions is not None else dict(_DEFAULT_PERMISSIONS)

        member = TeamMember(
            team_id=team_id,
            user_id=user_id,
            permissions=perms,
        )
        self.db.add(member)

        user = await self.db.get(User, user_id)
        if user is not None:
            user.team_id = team_id
            self.db.add(user)

        await self.db.flush()
        return member

    async def get_member(self, team_id: uuid.UUID, user_id: uuid.UUID) -> TeamMember | None:
        """Fetch a single team_member row."""
        result = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id,
                TeamMember.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def remove_member(self, team_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Kick a member: delete the team_member row and set user.team_id to NULL."""
        member = await self.get_member(team_id, user_id)
        if member is None:
            return False

        await self.db.delete(member)

        user = await self.db.get(User, user_id)
        if user is not None:
            user.team_id = None
            self.db.add(user)

        await self.db.flush()
        return True

    async def update_permissions(self, team_id: uuid.UUID, user_id: uuid.UUID, permissions: dict) -> bool:
        """Update a team member's per-module permissions."""
        member = await self.get_member(team_id, user_id)
        if member is None:
            return False

        member.permissions = permissions
        self.db.add(member)
        await self.db.flush()
        return True

    async def get_member_notebook(self, user_id: uuid.UUID, team_id: uuid.UUID) -> dict:
        """Return experiments and animals owned by the given user in the given team.

        Returns an empty dict if no data; fully implemented in Branch 6/8.
        """
        # Branch 6/8 implementations will add proper experiment and animal queries.
        # For now, return empty lists.
        return {"experiments": [], "animals": []}

    # ── Access grants ─────────────────────────────────────────────────────

    async def get_access_grants(self, team_id: uuid.UUID) -> dict | None:
        """Return the access_grants JSONB field from a team."""
        team = await self.db.get(Team, team_id)
        if team is None:
            return None
        return team.access_grants or {}

    async def update_access_grant(
        self, team_id: uuid.UUID, viewer_id: uuid.UUID, owner_id: uuid.UUID, granted: bool
    ) -> dict | None:
        """Add or remove a viewer→owner grant in the team's access_grants JSONB.

        If *granted*, ensure ``viewer_id`` is in the list for ``owner_id``.
        If not, remove it.
        """
        team = await self.db.get(Team, team_id)
        if team is None:
            return None

        grants = dict(team.access_grants or {})
        owner_key = str(owner_id)
        viewer_key = str(viewer_id)

        if granted:
            current = grants.get(viewer_key, [])
            if owner_key not in current:
                current = list(current) + [owner_key]
            grants[viewer_key] = current
        else:
            # Remove only the specific owner from this viewer's grants
            if viewer_key in grants:
                current = grants[viewer_key]
                if isinstance(current, list):
                    try:
                        current.remove(owner_key)
                    except ValueError:
                        pass  # owner_key wasn't in the list
                    if not current:
                        del grants[viewer_key]
                    else:
                        grants[viewer_key] = current
                else:
                    # Defensive: if it's not a list, pop the whole entry
                    grants.pop(viewer_key, None)

        team.access_grants = grants
        flag_modified(team, "access_grants")
        self.db.add(team)
        await self.db.flush()
        return grants

    # ── Private helpers ───────────────────────────────────────────────────

    async def _invite_code_exists(self, code: str) -> bool:
        result = await self.db.execute(
            select(Team.id).where(Team.invite_code == code)
        )
        return result.scalar_one_or_none() is not None
