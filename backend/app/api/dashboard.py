"""
Dashboard API — single aggregated stats endpoint.

GET /api/dashboard/stats  → DashboardStats (cached 60s per team in Redis)

All queries are scoped to the authenticated user's team_id.
Cache key: ``dashboard:{team_id}``
Cache invalidated automatically by TTL (60s); good enough for a dashboard.
"""
from __future__ import annotations

import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import AuthorizationException
from app.models.alert import Alert
from app.models.animal import Animal
from app.models.animal_facility import Mating
from app.models.experiment import Experiment
from app.models.inventory import Inventory
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from app.schemas.dashboard import DashboardStats, RecentAlert, RecentExperiment
from app.services import cache_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DashboardStats:
    """Aggregated KPIs for the authenticated user's team, cached 60s."""
    if user.team_id is None:
        return _empty_stats()

    team_id = user.team_id
    cache_key = f"dashboard:{team_id}"

    cached = await cache_service.get(cache_key)
    if cached:
        return DashboardStats(**cached)

    stats = await _build_stats(db, team_id)
    await cache_service.set(cache_key, stats.model_dump(mode="json"), ttl=60)
    return stats


# ── Builder ───────────────────────────────────────────────────────────────────

async def _build_stats(db: AsyncSession, team_id: uuid.UUID) -> DashboardStats:
    # ── Experiments ────────────────────────────────────────────────────────────
    exp_result = await db.execute(
        select(Experiment.status, func.count().label("n"))
        .where(Experiment.team_id == team_id)
        .group_by(Experiment.status)
    )
    by_status: dict[str, int] = {}
    total_experiments = 0
    active_experiments = 0
    for row in exp_result.all():
        by_status[row.status] = row.n
        total_experiments += row.n
        if row.status in ("En cours", "In progress"):
            active_experiments = row.n

    recent_exp_result = await db.execute(
        select(Experiment)
        .where(Experiment.team_id == team_id)
        .order_by(Experiment.created_at.desc())
        .limit(5)
    )
    recent_experiments = [
        RecentExperiment.model_validate(e) for e in recent_exp_result.scalars().all()
    ]

    # ── Inventory ─────────────────────────────────────────────────────────────
    inv_result = await db.execute(
        select(
            func.count().label("total"),
            func.sum(case((Inventory.quantity <= Inventory.threshold, 1), else_=0)).label("low"),
        ).where(Inventory.team_id == team_id)
    )
    inv_row = inv_result.one()
    total_inventory = inv_row.total or 0
    low_stock_items = int(inv_row.low or 0)

    # ── Alerts ────────────────────────────────────────────────────────────────
    alert_result = await db.execute(
        select(
            func.count().label("total"),
            func.sum(case((Alert.resolved.is_(False), 1), else_=0)).label("active"),
        ).where(Alert.team_id == team_id)
    )
    alert_row = alert_result.one()
    total_alerts = alert_row.total or 0
    active_alerts = int(alert_row.active or 0)

    recent_alert_result = await db.execute(
        select(Alert)
        .where(and_(Alert.team_id == team_id, Alert.resolved.is_(False)))
        .order_by(Alert.created_at.desc())
        .limit(4)
    )
    recent_alerts = [
        RecentAlert.model_validate(a) for a in recent_alert_result.scalars().all()
    ]

    # ── Animals ───────────────────────────────────────────────────────────────
    today = date.today()
    weaning_cutoff = today - timedelta(days=21)

    animal_result = await db.execute(
        select(
            func.count().label("total"),
            func.sum(
                case((Animal.status == "Vivant", 1), else_=0)
            ).label("live"),
            func.sum(
                case(
                    (
                        and_(
                            Animal.status == "Vivant",
                            Animal.birth_date.isnot(None),
                            Animal.birth_date <= weaning_cutoff,
                            Animal.tracking_status.in_(["Nouveau-né", "À sevrer"]),
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label("to_wean"),
        ).where(Animal.team_id == team_id)
    )
    anim_row = animal_result.one()
    live_animals = int(anim_row.live or 0)
    animals_to_wean = int(anim_row.to_wean or 0)

    mating_count = await db.scalar(
        select(func.count()).where(
            and_(Mating.team_id == team_id, Mating.status == "active")
        )
    ) or 0

    # ── Team ──────────────────────────────────────────────────────────────────
    team_result = await db.execute(select(Team).where(Team.id == team_id))
    team = team_result.scalar_one_or_none()
    team_name = team.name if team else None

    member_count = await db.scalar(
        select(func.count()).where(TeamMember.team_id == team_id)
    ) or 0

    return DashboardStats(
        total_experiments=total_experiments,
        active_experiments=active_experiments,
        experiments_by_status=by_status,
        recent_experiments=recent_experiments,
        total_inventory=total_inventory,
        low_stock_items=low_stock_items,
        active_alerts=active_alerts,
        total_alerts=total_alerts,
        recent_alerts=recent_alerts,
        live_animals=live_animals,
        animals_to_wean=animals_to_wean,
        active_matings=mating_count,
        team_members=member_count,
        team_name=team_name,
    )


def _empty_stats() -> DashboardStats:
    return DashboardStats(
        total_experiments=0, active_experiments=0,
        experiments_by_status={}, recent_experiments=[],
        total_inventory=0, low_stock_items=0,
        active_alerts=0, total_alerts=0, recent_alerts=[],
        live_animals=0, animals_to_wean=0, active_matings=0,
        team_members=0, team_name=None,
    )
