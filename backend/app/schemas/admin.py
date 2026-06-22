"""
Pydantic v2 schemas for the Admin Panel.

Request/Response split following DEVELOPMENT_GUIDE.md Section 11.7.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ══════════════════════════════════════════════════════════════════════════════
# Request schemas
# ══════════════════════════════════════════════════════════════════════════════

class AdminUserUpdate(BaseModel):
    """PATCH /api/admin/users/{id} — admin-only user edit."""
    is_active: bool | None = None
    is_admin: bool | None = None
    name: str | None = None
    role: str | None = None
    lab: str | None = None


class AdminTeamUpdate(BaseModel):
    """PATCH /api/admin/teams/{id} — admin-only team edit."""
    plan: str | None = None
    is_active: bool | None = None
    name: str | None = None

    @field_validator("plan")
    @classmethod
    def valid_plan(cls, v: str | None) -> str | None:
        if v is not None and v not in ("free", "pro", "enterprise"):
            raise ValueError('plan must be one of: free, pro, enterprise')
        return v


class AdminAddUserToTeam(BaseModel):
    """POST /api/admin/teams/{id}/add-user — accepts user_id OR email."""
    user_id: uuid.UUID | None = None
    email: str | None = None

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: str | None) -> str | None:
        return v.lower().strip() if v else None


class AnnouncementCreate(BaseModel):
    """POST /api/admin/announcements."""
    title: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1)
    level: str = Field("info")
    target_teams: list[uuid.UUID] = Field(default_factory=list)
    is_active: bool = True
    expires_at: datetime | None = None

    @field_validator("level")
    @classmethod
    def valid_level(cls, v: str) -> str:
        if v not in ("info", "warning", "critical"):
            raise ValueError("level must be one of: info, warning, critical")
        return v

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        return v.strip()


class AnnouncementUpdate(BaseModel):
    """PATCH /api/admin/announcements/{id}."""
    title: str | None = None
    message: str | None = None
    level: str | None = None
    target_teams: list[uuid.UUID] | None = None
    is_active: bool | None = None
    expires_at: datetime | None = None

    @field_validator("level")
    @classmethod
    def valid_level(cls, v: str | None) -> str | None:
        if v is not None and v not in ("info", "warning", "critical"):
            raise ValueError("level must be one of: info, warning, critical")
        return v


# ══════════════════════════════════════════════════════════════════════════════
# Response schemas
# ══════════════════════════════════════════════════════════════════════════════

class AdminStatsUsers(BaseModel):
    total: int
    active: int
    suspended: int
    admins: int
    new_this_week: int
    new_this_month: int


class AdminStatsTeams(BaseModel):
    total: int
    active: int
    free: int
    pro: int
    enterprise: int


class AdminStatsExperiments(BaseModel):
    total: int
    created_this_week: int


class AdminStatsAnimals(BaseModel):
    total: int
    alive: int


class AdminStatsInventory(BaseModel):
    total_items: int
    low_stock: int


class TeamStorageInfo(BaseModel):
    team_name: str
    gb: float


class AdminStatsStorage(BaseModel):
    total_gb: float
    by_team: list[TeamStorageInfo]


class WeekCount(BaseModel):
    week: str
    count: int


class AdminStats(BaseModel):
    users: AdminStatsUsers
    teams: AdminStatsTeams
    experiments: AdminStatsExperiments
    animals: AdminStatsAnimals
    inventory: AdminStatsInventory
    storage: AdminStatsStorage
    active_sessions: int
    alerts_unresolved: int
    registrations_by_week: list[WeekCount]
    experiments_by_week: list[WeekCount]


# ── User management ───────────────────────────────────────────────────────────

class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str
    role: str
    lab: str | None
    team_id: uuid.UUID | None
    is_admin: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AdminUserDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str
    role: str
    lab: str | None
    team_id: uuid.UUID | None
    is_admin: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime
    team_name: str | None
    team_plan: str | None
    experiments_count: int
    animals_count: int
    inventory_items_count: int


class AdminUserPaginated(BaseModel):
    items: list[AdminUserOut]
    total: int
    page: int
    pages: int
    limit: int


class ImpersonateResponse(BaseModel):
    access_token: str
    user: AdminUserOut


# ── Team management ───────────────────────────────────────────────────────────

class AdminTeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    invite_code: str
    created_by: uuid.UUID | None
    plan: str
    is_active: bool
    created_at: datetime
    last_activity_at: datetime | None
    member_count: int | None = None


class AdminTeamDetail(BaseModel):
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
    members: list[AdminUserOut]
    experiment_count: int
    animal_count: int
    inventory_item_count: int


class AdminTeamPaginated(BaseModel):
    items: list[AdminTeamOut]
    total: int
    page: int
    pages: int
    limit: int


class RegenerateCodeResponse(BaseModel):
    invite_code: str


# ── System health ─────────────────────────────────────────────────────────────

class ServiceStatus(BaseModel):
    status: str          # 'ok' | 'error' | 'unknown'
    latency_ms: float | None = None
    message: str | None = None


class ServiceHealth(BaseModel):
    postgres: ServiceStatus
    redis:    ServiceStatus
    minio:    ServiceStatus
    api:      ServiceStatus
    frontend: ServiceStatus


class AlertEngineInfo(BaseModel):
    running: bool
    last_run_at: datetime | None
    last_run_error: str | None
    last_run_alerts_created: int
    next_run_at: datetime | None = None
    status: str = 'unknown'   # 'running' | 'stopped' | 'error'


class SystemHealth(BaseModel):
    services: ServiceHealth
    alert_engine: AlertEngineInfo
    ws_connections: int
    refresh_tokens_count: int
    sentry_dsn_configured: bool
    sentry_recent_errors: list[dict] | None = None


class StorageBreakdown(BaseModel):
    team_id: uuid.UUID
    team_name: str
    gb_used: float
    file_count: int


# ── Announcements ─────────────────────────────────────────────────────────────

class AnnouncementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    message: str
    level: str
    target_teams: list[uuid.UUID]
    is_active: bool
    expires_at: datetime | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


class AnnouncementPaginated(BaseModel):
    items: list[AnnouncementOut]
    total: int
    page: int
    pages: int
    limit: int


# ── Audit log ─────────────────────────────────────────────────────────────────

class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    admin_id: uuid.UUID
    action: str
    target_type: str | None
    target_id: uuid.UUID | None
    detail: dict | None
    ip_address: str | None
    created_at: datetime


class AuditLogPaginated(BaseModel):
    items: list[AuditLogOut]
    total: int
    page: int
    pages: int
    limit: int
