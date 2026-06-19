"""
Pydantic v2 schemas for team endpoints.

Branch 4 — Teams: create, join, manage teams with permissions.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


# ── Requests ──────────────────────────────────────────────────────────────────

class CreateTeamRequest(BaseModel):
    name: str


class JoinTeamRequest(BaseModel):
    invite_code: str


class PermissionsUpdate(BaseModel):
    permissions: dict


class AccessGrantUpdate(BaseModel):
    viewer_id: uuid.UUID
    owner_id: uuid.UUID
    granted: bool


# ── Responses ─────────────────────────────────────────────────────────────────

class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    invite_code: str
    created_by: uuid.UUID | None
    access_grants: dict
    plan: str
    is_active: bool
    last_activity_at: datetime | None
    created_at: datetime


class TeamMemberResponse(BaseModel):
    """A user that belongs to the team, with their per-module permissions."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    role: str
    lab: str | None
    team_id: uuid.UUID | None
    permissions: dict


class TeamDetailResponse(BaseModel):
    """Returned by GET /api/teams/my."""
    team: TeamResponse
    members: list[TeamMemberResponse]


class AccessGrantsResponse(BaseModel):
    access_grants: dict


class NotebookResponse(BaseModel):
    experiments: list = []
    animals: list = []
