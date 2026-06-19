"""
Repository layer for Alerts.

All SQLAlchemy queries live here.
Follows DEVELOPMENT_GUIDE.md Section 11.2.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert
from app.repositories.base import BaseRepository
from app.schemas.alerts import AlertStats


class AlertRepository(BaseRepository[Alert]):

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Alert, db)

    # ── Queries ───────────────────────────────────────────────────────────────

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        tab: str = "all",        # all | auto | manual | mentions | resolved
        level: str | None = None,
        category: str | None = None,
        current_user_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 30,
    ) -> tuple[list[Alert], int]:
        """Paginated alerts for a team, filtered by tab and optional level/category."""
        query = select(Alert).where(Alert.team_id == team_id)

        if tab == "resolved":
            query = query.where(Alert.resolved.is_(True))
        elif tab == "auto":
            query = query.where(and_(Alert.type == "auto", Alert.resolved.is_(False)))
        elif tab == "manual":
            query = query.where(and_(Alert.type == "manual", Alert.resolved.is_(False)))
        elif tab == "mentions":
            if current_user_id:
                query = query.where(
                    and_(
                        Alert.mentions.contains([current_user_id]),
                        Alert.resolved.is_(False),
                    )
                )
            else:
                query = query.where(Alert.resolved.is_(False))
        else:  # "all"
            query = query.where(Alert.resolved.is_(False))

        if level:
            query = query.where(Alert.level == level)
        if category:
            query = query.where(Alert.category == category)

        count_sub = query.subquery()
        total = await self.db.scalar(select(func.count()).select_from(count_sub))

        result = await self.db.execute(
            query.order_by(Alert.created_at.desc()).offset(skip).limit(limit)
        )
        return list(result.scalars().all()), total or 0

    async def get_for_team(self, alert_id: uuid.UUID, team_id: uuid.UUID) -> Alert | None:
        result = await self.db.execute(
            select(Alert).where(and_(Alert.id == alert_id, Alert.team_id == team_id))
        )
        return result.scalar_one_or_none()

    async def resolve(
        self, alert: Alert, resolved_by: uuid.UUID
    ) -> Alert:
        alert.resolved = True
        alert.resolved_at = datetime.now(timezone.utc)
        alert.resolved_by = resolved_by
        self.db.add(alert)
        await self.db.flush()
        return alert

    async def bulk_resolve_auto(self, team_id: uuid.UUID, resolved_by: uuid.UUID) -> int:
        """Resolve all unresolved auto-alerts for a team. Returns count resolved."""
        result = await self.db.execute(
            select(Alert).where(
                and_(
                    Alert.team_id == team_id,
                    Alert.type == "auto",
                    Alert.resolved.is_(False),
                )
            )
        )
        alerts = list(result.scalars().all())
        now = datetime.now(timezone.utc)
        for a in alerts:
            a.resolved = True
            a.resolved_at = now
            a.resolved_by = resolved_by
            self.db.add(a)
        await self.db.flush()
        return len(alerts)

    async def get_stats(
        self, team_id: uuid.UUID, current_user_id: uuid.UUID | None = None
    ) -> AlertStats:
        """Aggregate counts for the given team."""
        base = select(Alert).where(Alert.team_id == team_id)

        total = await self.db.scalar(
            select(func.count()).select_from(base.subquery())
        ) or 0
        unresolved = await self.db.scalar(
            select(func.count()).select_from(
                base.where(Alert.resolved.is_(False)).subquery()
            )
        ) or 0

        def _count_where(*conditions):
            return select(func.count()).select_from(
                base.where(and_(*conditions)).subquery()
            )

        critical = await self.db.scalar(_count_where(Alert.level == "critical", Alert.resolved.is_(False))) or 0
        warning = await self.db.scalar(_count_where(Alert.level == "warning", Alert.resolved.is_(False))) or 0
        info = await self.db.scalar(_count_where(Alert.level == "info", Alert.resolved.is_(False))) or 0
        auto = await self.db.scalar(_count_where(Alert.type == "auto", Alert.resolved.is_(False))) or 0
        manual = await self.db.scalar(_count_where(Alert.type == "manual", Alert.resolved.is_(False))) or 0

        mentions = 0
        if current_user_id:
            mentions = await self.db.scalar(
                _count_where(
                    Alert.mentions.contains([current_user_id]),
                    Alert.resolved.is_(False),
                )
            ) or 0

        return AlertStats(
            total=total, unresolved=unresolved, critical=critical,
            warning=warning, info=info, auto=auto, manual=manual, mentions=mentions,
        )

    async def trigger_engine_run(self) -> None:
        """Manually trigger an alert engine run (admin/debug use)."""
        from app.services.alert_engine import run_all_checks
        await run_all_checks()
