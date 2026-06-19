"""
Database queries for the ``exp_files`` table.

Follows Section 11.2 (Repository Pattern): all SQLAlchemy queries live in
repositories, never in route handlers or services.
"""
from __future__ import annotations

import uuid

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.exp_file import ExpFile


class FileRepository:
    """Thin data-access layer for ExpFile records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, file_id: uuid.UUID) -> ExpFile | None:
        """Fetch a single exp_file row by primary key."""
        return await self.db.get(ExpFile, file_id)

    async def list_by_experiment(self, exp_id: uuid.UUID) -> list[ExpFile]:
        """Return all files attached to a given experiment (ordered newest first)."""
        result = await self.db.execute(
            select(ExpFile)
            .where(ExpFile.exp_id == exp_id)
            .order_by(ExpFile.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(self, data: dict) -> ExpFile:
        """Insert a new row, flush to populate defaults, and return the ORM object."""
        obj = ExpFile(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def delete(self, file_id: uuid.UUID) -> bool:
        """Delete by primary key. Returns True if a row was removed."""
        obj = await self.get_by_id(file_id)
        if obj is None:
            return False
        await self.db.delete(obj)
        await self.db.flush()
        return True


# ── FastAPI dependency ────────────────────────────────────────────────────────


def get_file_repo(db: AsyncSession = Depends(get_db)) -> FileRepository:
    """Inject a per-request FileRepository (used via ``Depends`` in routes)."""
    return FileRepository(db)
