"""
Repository layer for Protocols.

All SQLAlchemy queries live here — routes must never import select() directly.
Follows DEVELOPMENT_GUIDE.md Section 11.2.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.protocol import Protocol
from app.repositories.base import BaseRepository


class ProtocolRepository(BaseRepository[Protocol]):
    """Data-access layer for the ``protocols`` table."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Protocol, db)

    # ── Queries ───────────────────────────────────────────────────────────────

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        category: str | None = None,
        search: str | None = None,
        tags: list[str] | None = None,
        archived: bool = False,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Protocol], int]:
        """Paginated, filterable list scoped to a team.

        Filters are ANDed together.  ``archived=False`` (default) returns only
        active protocols; ``archived=True`` returns only archived ones.
        """
        query = select(Protocol).where(
            and_(Protocol.team_id == team_id, Protocol.archived == archived)
        )

        if category:
            query = query.where(Protocol.category == category)

        if search:
            term = f"%{search.strip()}%"
            query = query.where(
                or_(
                    Protocol.name.ilike(term),
                    Protocol.description.ilike(term),
                    Protocol.category.ilike(term),
                    Protocol.steps.ilike(term),
                )
            )

        if tags:
            # Filter protocols that contain ALL requested tags (strict subset)
            for tag in tags:
                query = query.where(Protocol.tags.contains([tag]))

        count_sub = query.subquery()
        total = await self.db.scalar(select(func.count()).select_from(count_sub))

        result = await self.db.execute(
            query.order_by(Protocol.updated_at.desc()).offset(skip).limit(limit)
        )
        return list(result.scalars().all()), total or 0

    async def get_for_team(
        self, protocol_id: uuid.UUID, team_id: uuid.UUID
    ) -> Protocol | None:
        """Fetch a single protocol — always scoped to the team."""
        result = await self.db.execute(
            select(Protocol).where(
                and_(Protocol.id == protocol_id, Protocol.team_id == team_id)
            )
        )
        return result.scalar_one_or_none()

    async def get_categories(self, team_id: uuid.UUID) -> list[str]:
        """Distinct categories used by this team, sorted alphabetically."""
        result = await self.db.execute(
            select(Protocol.category)
            .where(and_(Protocol.team_id == team_id, Protocol.category.isnot(None)))
            .distinct()
            .order_by(Protocol.category.asc())
        )
        return [row for (row,) in result.all() if row]

    async def duplicate(
        self, source: Protocol, created_by: uuid.UUID
    ) -> Protocol:
        """Create a copy of *source*, reset usage_count and archived flag."""
        copy = Protocol(
            team_id=source.team_id,
            name=f"{source.name} (Copie)",
            category=source.category,
            description=source.description,
            steps=source.steps,
            tags=list(source.tags),
            reagents=source.reagents,
            conditions=source.conditions,
            archived=False,
            usage_count=0,
            created_by=created_by,
            # OLA-1 new fields
            recommended_reagents=list(source.recommended_reagents or []),
            recommended_antibodies=list(source.recommended_antibodies or []),
            experimental_conditions=source.experimental_conditions,
            linked_files=list(source.linked_files or []),
        )
        self.db.add(copy)
        await self.db.flush()
        return copy

    async def toggle_archive(self, protocol: Protocol) -> Protocol:
        """Flip the ``archived`` flag; return the updated object."""
        protocol.archived = not protocol.archived
        self.db.add(protocol)
        await self.db.flush()
        return protocol

    async def increment_usage(self, protocol_id: uuid.UUID) -> None:
        """Atomically increment usage_count for a protocol."""
        from sqlalchemy import update
        await self.db.execute(
            update(Protocol)
            .where(Protocol.id == protocol_id)
            .values(usage_count=Protocol.usage_count + 1)
        )

    async def get_all_tags(self, team_id: uuid.UUID) -> list[str]:
        """Distinct tags used across all protocols for this team."""
        result = await self.db.execute(
            select(func.unnest(Protocol.tags).label("tag"))
            .where(Protocol.team_id == team_id)
            .distinct()
            .order_by("tag")
        )
        return [row.tag for row in result.all()]

    async def bulk_create(
        self, team_id: uuid.UUID, created_by: uuid.UUID, items: list[dict[str, Any]]
    ) -> tuple[int, list[str]]:
        """Import multiple protocols in one transaction.

        Returns (imported_count, list_of_error_messages).
        Skips rows that fail validation rather than aborting the whole batch.
        """
        imported = 0
        errors: list[str] = []

        for i, item in enumerate(items, start=1):
            name = (item.get("name") or "").strip()
            if not name:
                errors.append(f"Ligne {i}: nom manquant.")
                continue
            proto = Protocol(
                team_id=team_id,
                created_by=created_by,
                name=name,
                category=item.get("category"),
                description=item.get("description"),
                steps=item.get("steps"),
                tags=item.get("tags") or [],
                reagents=item.get("reagents"),
                conditions=item.get("conditions"),
            )
            self.db.add(proto)
            imported += 1

        await self.db.flush()
        return imported, errors
