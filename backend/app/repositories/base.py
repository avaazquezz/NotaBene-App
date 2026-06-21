"""
Generic CRUD BaseRepository.

See DEVELOPMENT_GUIDE.md Section 11.2 — used by all domain repos.
"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """Thin data-access layer providing standard CRUD operations."""

    def __init__(self, model: type[T], db: AsyncSession) -> None:
        self.model = model
        self.db = db

    async def get_by_id(self, id: Any) -> T | None:
        """Fetch a single row by primary key."""
        return await self.db.get(self.model, id)

    async def list(
        self, skip: int = 0, limit: int = 20, **filters: Any,
    ) -> tuple[list[T], int]:
        """Return rows matching optional column-value filters + total count."""
        query = select(self.model)
        for key, value in filters.items():
            if value is not None and hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)

        count_sub = query.subquery()
        total = await self.db.scalar(
            select(func.count()).select_from(count_sub),
        )

        result = await self.db.execute(
            query.order_by(self.model.created_at.desc()).offset(skip).limit(limit),
        )
        return list(result.scalars().all()), total or 0

    async def create(self, data: dict[str, Any]) -> T:
        """Insert a new row, flush to populate defaults, return ORM object."""
        obj = self.model(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def update(self, id: Any, data: dict[str, Any]) -> T | None:
        """Partial update by primary key. Returns None if not found."""
        obj = await self.get_by_id(id)
        if obj is None:
            return None
        for key, value in data.items():
            if hasattr(obj, key):
                setattr(obj, key, value)
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def delete(self, id: Any) -> bool:
        """Delete by primary key. Returns True if a row was removed."""
        obj = await self.get_by_id(id)
        if obj is None:
            return False
        await self.db.delete(obj)
        await self.db.flush()
        return True
