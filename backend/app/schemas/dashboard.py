"""Pydantic v2 output schema for GET /api/dashboard/stats."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RecentExperiment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    type: str | None
    status: str
    created_at: datetime


class RecentAlert(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str | None
    message: str
    level: str
    category: str | None
    created_at: datetime


class DashboardStats(BaseModel):
    # Experiments
    total_experiments: int
    active_experiments: int
    experiments_by_status: dict[str, int]
    recent_experiments: list[RecentExperiment]

    # Inventory
    total_inventory: int
    low_stock_items: int

    # Alerts
    active_alerts: int
    total_alerts: int
    recent_alerts: list[RecentAlert]

    # Animals
    live_animals: int
    animals_to_wean: int
    active_matings: int

    # Team
    team_members: int
    team_name: str | None
