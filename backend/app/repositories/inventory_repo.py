"""
Repository layer for inventory items and orders.

Follows DEVELOPMENT_GUIDE.md Section 11.2 — all SQLAlchemy queries live here.
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.inventory import Inventory
from app.models.order import Order
from app.repositories.base import BaseRepository


class InventoryRepository(BaseRepository[Inventory]):
    """Data access for the ``inventory`` table."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Inventory, db)

    # ── Queries ──────────────────────────────────────────────────────────────

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        category: str | None = None,
        status: str | None = None,
        search: str | None = None,
        show_exhausted: bool = False,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Inventory], int]:
        """Paginated list filtered by team + optional category/status/search."""
        query = select(Inventory).where(Inventory.team_id == team_id)

        if category:
            query = query.where(Inventory.category == category)
        if status:
            query = query.where(Inventory.status == status)
        if search:
            query = query.where(
                or_(
                    Inventory.name.ilike(f"%{search}%"),
                    Inventory.supplier.ilike(f"%{search}%"),
                    Inventory.reference.ilike(f"%{search}%"),
                    Inventory.lot.ilike(f"%{search}%"),
                )
            )
        if not show_exhausted:
            query = query.where(Inventory.quantity > 0)

        count_sub = query.subquery()
        total = await self.db.scalar(
            select(func.count()).select_from(count_sub),
        )

        result = await self.db.execute(
            query.order_by(Inventory.name.asc()).offset(skip).limit(limit),
        )
        return list(result.scalars().all()), total or 0

    async def get_for_team(
        self, item_id: uuid.UUID, team_id: uuid.UUID,
    ) -> Inventory | None:
        """Fetch a single inventory item — scoped to team."""
        result = await self.db.execute(
            select(Inventory).where(
                and_(Inventory.id == item_id, Inventory.team_id == team_id),
            )
        )
        return result.scalar_one_or_none()

    async def find_duplicates(
        self, team_id: uuid.UUID, name: str, supplier: str | None, reference: str | None,
    ) -> list[Inventory]:
        """Detect potential duplicates by name + supplier + reference."""
        query = select(Inventory).where(
            and_(
                Inventory.team_id == team_id,
                Inventory.name == name,
            )
        )
        if supplier:
            query = query.where(Inventory.supplier == supplier)
        if reference:
            query = query.where(Inventory.reference == reference)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_categories(self, team_id: uuid.UUID) -> list[str]:
        """Return distinct category values for a team's inventory."""
        result = await self.db.execute(
            select(Inventory.category)
            .where(Inventory.team_id == team_id)
            .where(Inventory.category.isnot(None))
            .distinct()
            .order_by(Inventory.category)
        )
        return [row[0] for row in result.all() if row[0]]

    async def get_alerts(self, team_id: uuid.UUID) -> list[Inventory]:
        """Return items where quantity <= threshold OR date_expiry within 30 days."""
        from datetime import timedelta

        today = date.today()
        expiry_soon_cutoff = today + timedelta(days=30)
        result = await self.db.execute(
            select(Inventory).where(
                and_(
                    Inventory.team_id == team_id,
                    or_(
                        Inventory.quantity <= Inventory.threshold,
                        Inventory.date_expiry <= expiry_soon_cutoff,
                    ),
                )
            )
        )
        return list(result.scalars().all())

    async def get_low_stock(self, team_id: uuid.UUID) -> int:
        """Count items where 0 < quantity <= threshold."""
        total = await self.db.scalar(
            select(func.count()).where(
                and_(
                    Inventory.team_id == team_id,
                    Inventory.quantity > 0,
                    Inventory.quantity <= Inventory.threshold,
                )
            )
        )
        return total or 0

    async def bulk_insert(self, items: list[dict[str, Any]]) -> list[Inventory]:
        """Insert many inventory rows at once, return ORM objects."""
        objs = [Inventory(**data) for data in items]
        self.db.add_all(objs)
        await self.db.flush()
        return objs


class OrderRepository(BaseRepository[Order]):
    """Data access for the ``orders`` table."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Order, db)

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        status: str | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Order], int]:
        """Paginated list filtered by team + optional status/search."""
        query = select(Order).where(Order.team_id == team_id)

        if status:
            query = query.where(Order.status == status)
        if search:
            query = query.where(
                or_(
                    Order.product_name.ilike(f"%{search}%"),
                    Order.supplier.ilike(f"%{search}%"),
                    Order.reference.ilike(f"%{search}%"),
                )
            )

        count_sub = query.subquery()
        total = await self.db.scalar(
            select(func.count()).select_from(count_sub),
        )

        result = await self.db.execute(
            query.order_by(Order.created_at.desc()).offset(skip).limit(limit),
        )
        return list(result.scalars().all()), total or 0

    async def get_for_team(
        self, order_id: uuid.UUID, team_id: uuid.UUID,
    ) -> Order | None:
        """Fetch a single order — scoped to team."""
        result = await self.db.execute(
            select(Order).where(
                and_(Order.id == order_id, Order.team_id == team_id),
            )
        )
        return result.scalar_one_or_none()
