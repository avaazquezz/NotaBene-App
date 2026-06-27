"""
Pydantic v2 schemas for Alerts.

Follows DEVELOPMENT_GUIDE.md Section 11.7 — Input / Output split.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ══════════════════════════════════════════════════════════════════════════════
# Input
# ══════════════════════════════════════════════════════════════════════════════

VALID_LEVELS = {"info", "warning", "critical"}
VALID_PRIORITIES = {"low", "medium", "high", "critical"}


class ManualAlertCreate(BaseModel):
    """Body for POST /api/alerts — manual alert creation."""

    title: str = Field(..., min_length=1, max_length=500)
    message: str = Field(..., min_length=1)
    level: str = Field("info")
    priority: str = Field("medium")
    category: str | None = Field(None, max_length=100)
    source_type: str | None = None
    inventory_item_id: uuid.UUID | None = None
    destinations: list[uuid.UUID] = Field(default_factory=list)
    mentions: list[uuid.UUID] = Field(default_factory=list)
    deadline: date | None = None

    @field_validator("level")
    @classmethod
    def valid_level(cls, v: str) -> str:
        if v not in VALID_LEVELS:
            raise ValueError(f"level must be one of {sorted(VALID_LEVELS)}")
        return v

    @field_validator("priority")
    @classmethod
    def valid_priority(cls, v: str) -> str:
        if v not in VALID_PRIORITIES:
            raise ValueError(f"priority must be one of {sorted(VALID_PRIORITIES)}")
        return v

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        return v.strip()


class AlertResolveRequest(BaseModel):
    """Optional body for POST /api/alerts/{id}/resolve."""
    resolution_note: str | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Output
# ══════════════════════════════════════════════════════════════════════════════

class AlertOut(BaseModel):
    """Full alert response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    title: str | None
    message: str
    level: str
    priority: str
    category: str | None
    source: str | None
    source_type: str | None
    inventory_item_id: uuid.UUID | None
    destinations: list[uuid.UUID]
    type: str
    alert_key: str | None
    mentions: list[uuid.UUID]
    resolved: bool
    resolved_at: datetime | None
    resolved_by: uuid.UUID | None
    deadline: date | None
    created_by: uuid.UUID | None
    created_at: datetime


class AlertPaginated(BaseModel):
    items: list[AlertOut]
    total: int
    page: int
    pages: int
    limit: int


class AlertStats(BaseModel):
    """Quick counts for dashboard badge and stats endpoint."""
    total: int
    unresolved: int
    critical: int
    warning: int
    info: int
    auto: int
    manual: int
    mentions: int
