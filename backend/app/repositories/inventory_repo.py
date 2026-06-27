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


def _compute_batch_status(date_expiry, date_ouverture) -> str:
    """Compute batch status from dates."""
    if date_expiry:
        from datetime import date as date_type
        today = date_type.today()
        diff = (date_expiry - today).days
        if diff < 0:
            return "Expiré"
        if diff <= 14:
            return "Proche péremption"
    if date_ouverture:
        return "Ouvert"
    return "Neuf"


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


class InventoryBatchRepository:
    """Data access for the ``inventory_batches`` table."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_for_item(
        self, inventory_id: uuid.UUID, *, show_exhausted: bool = False
    ) -> list:
        from app.models.inventory_batch import InventoryBatch
        query = select(InventoryBatch).where(InventoryBatch.inventory_id == inventory_id)
        if not show_exhausted:
            query = query.where(InventoryBatch.status != "Agotado")
        query = query.order_by(InventoryBatch.created_at.asc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, batch_id: uuid.UUID):
        from app.models.inventory_batch import InventoryBatch
        result = await self.db.execute(
            select(InventoryBatch).where(InventoryBatch.id == batch_id)
        )
        return result.scalar_one_or_none()

    async def create_batch(
        self,
        inventory_id: uuid.UUID,
        data: dict,
        created_by: uuid.UUID | None = None,
    ):
        from app.models.inventory_batch import InventoryBatch
        # Auto-compute status from dates
        status = _compute_batch_status(data.get("date_expiry"), data.get("date_ouverture"))
        batch = InventoryBatch(
            inventory_id=inventory_id,
            status=status,
            created_by=created_by,
            **data,
        )
        self.db.add(batch)
        await self.db.flush()
        await self.db.refresh(batch)
        return batch

    async def recompute_inventory_quantity(
        self, inventory_id: uuid.UUID, inv_repo: "InventoryRepository"
    ) -> int:
        """Sum quantities of all non-Agotado batches, update inventory.quantity."""
        from app.models.inventory_batch import InventoryBatch
        total = await self.db.scalar(
            select(func.coalesce(func.sum(InventoryBatch.quantity), 0)).where(
                InventoryBatch.inventory_id == inventory_id,
                InventoryBatch.status != "Agotado",
            )
        )
        total = total or 0
        await inv_repo.update(inventory_id, {"quantity": total})
        return total

    async def get_linked_experiments(
        self, inventory_id: uuid.UUID, team_id: uuid.UUID
    ) -> list[dict]:
        """Return experiments that reference this inventory item in products_used JSONB."""
        from app.models.experiment import Experiment
        from sqlalchemy.dialects.postgresql import JSONB
        from sqlalchemy import cast
        result = await self.db.execute(
            select(
                Experiment.id,
                Experiment.title,
                Experiment.status,
                Experiment.created_at,
                Experiment.created_by,
            ).where(
                Experiment.team_id == team_id,
                cast(Experiment.products_used, JSONB).contains(
                    [{"inventory_item_id": str(inventory_id)}]
                ),
            ).order_by(Experiment.created_at.desc())
        )
        rows = result.all()
        return [
            {
                "id": str(r.id),
                "title": r.title,
                "status": r.status,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "created_by": str(r.created_by) if r.created_by else None,
            }
            for r in rows
        ]
