"""
ExperimentRepository — CRUD + filtered list with eager loading.
Uses selectinload() for all relations to avoid N+1 queries.
"""
from __future__ import annotations

import math
import uuid

from fastapi import Depends
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.exp_file import ExpFile
from app.models.exp_note import ExpNote
from app.models.exp_step import ExpStep
from app.models.experiment import Experiment


class ExperimentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_filtered(
        self, team_id: uuid.UUID, *,
        project_id: uuid.UUID | None = None,
        status: str | None = None,
        search: str | None = None,
        page: int = 1, limit: int = 20,
    ) -> dict:
        base = select(Experiment).where(Experiment.team_id == team_id)
        if project_id:
            base = base.where(Experiment.project_id == project_id)
        if status:
            base = base.where(Experiment.status == status)
        if search:
            pattern = f"%{search}%"
            base = base.where(or_(
                Experiment.title.ilike(pattern),
                Experiment.type.ilike(pattern),
                func.array_to_string(Experiment.tags, ",").ilike(pattern),
            ))

        count_q = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_q)).scalar_one() or 0
        pages = max(1, math.ceil(total / limit))
        offset = (page - 1) * limit

        items_q = (
            base
            .options(
                selectinload(Experiment.steps),
                selectinload(Experiment.notes),
                selectinload(Experiment.files),
            )
            .order_by(Experiment.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.db.execute(items_q)
        items = list(result.scalars().all())

        return {"items": items, "total": total, "page": page, "pages": pages, "limit": limit}

    async def get_by_id(self, exp_id: uuid.UUID) -> Experiment | None:
        return await self.db.get(Experiment, exp_id)

    async def get_full(self, exp_id: uuid.UUID) -> Experiment | None:
        result = await self.db.execute(
            select(Experiment)
            .options(
                selectinload(Experiment.steps),
                selectinload(Experiment.notes),
                selectinload(Experiment.files),
            )
            .where(Experiment.id == exp_id)
        )
        return result.scalar_one_or_none()

    async def create(self, data: dict) -> Experiment:
        obj = Experiment(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def update(self, exp: Experiment, data: dict) -> Experiment:
        for key, value in data.items():
            if value is not None:
                setattr(exp, key, value)
        await self.db.flush()
        return exp

    async def delete(self, exp: Experiment) -> bool:
        await self.db.delete(exp)
        await self.db.flush()
        return True

    async def add_step(self, exp_id: uuid.UUID, data: dict) -> ExpStep:
        if data.get("step_order") is None:
            count_result = await self.db.execute(
                select(func.count()).where(ExpStep.exp_id == exp_id)
            )
            data["step_order"] = count_result.scalar_one() + 1
        data["exp_id"] = exp_id
        obj = ExpStep(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def get_step(self, exp_id: uuid.UUID, step_id: uuid.UUID) -> ExpStep | None:
        result = await self.db.execute(
            select(ExpStep).where(ExpStep.id == step_id, ExpStep.exp_id == exp_id)
        )
        return result.scalar_one_or_none()

    async def delete_step(self, step: ExpStep) -> bool:
        await self.db.delete(step)
        await self.db.flush()
        return True

    async def list_notes(self, exp_id: uuid.UUID, note_type: str | None = None) -> list[ExpNote]:
        base = select(ExpNote).where(ExpNote.exp_id == exp_id).order_by(ExpNote.created_at.desc())
        if note_type:
            base = base.where(ExpNote.note_type == note_type)
        result = await self.db.execute(base)
        return list(result.scalars().all())

    async def add_note(self, exp_id: uuid.UUID, data: dict) -> ExpNote:
        data["exp_id"] = exp_id
        obj = ExpNote(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def get_note(self, exp_id: uuid.UUID, note_id: uuid.UUID) -> ExpNote | None:
        result = await self.db.execute(
            select(ExpNote).where(ExpNote.id == note_id, ExpNote.exp_id == exp_id)
        )
        return result.scalar_one_or_none()

    async def update_note(self, note: ExpNote, data: dict) -> ExpNote:
        for key, value in data.items():
            setattr(note, key, value)
        await self.db.flush()
        return note

    async def delete_note(self, note: ExpNote) -> bool:
        await self.db.delete(note)
        await self.db.flush()
        return True

    async def list_files(self, exp_id: uuid.UUID) -> list[ExpFile]:
        result = await self.db.execute(
            select(ExpFile).where(ExpFile.exp_id == exp_id).order_by(ExpFile.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_file(self, exp_id: uuid.UUID, file_id: uuid.UUID) -> ExpFile | None:
        result = await self.db.execute(
            select(ExpFile).where(ExpFile.id == file_id, ExpFile.exp_id == exp_id)
        )
        return result.scalar_one_or_none()

    async def add_file(self, exp_id: uuid.UUID, data: dict) -> ExpFile:
        data["exp_id"] = exp_id
        obj = ExpFile(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def delete_file(self, file: ExpFile) -> bool:
        await self.db.delete(file)
        await self.db.flush()
        return True


def get_experiment_repo(db: AsyncSession = Depends(get_db)) -> ExperimentRepository:
    return ExperimentRepository(db)
