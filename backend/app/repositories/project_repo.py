"""
ProjectRepository — CRUD for the ``projects`` table.
"""
from __future__ import annotations

import uuid

from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.project import Project


class ProjectRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_by_team(self, team_id: uuid.UUID) -> list[Project]:
        result = await self.db.execute(
            select(Project)
            .where(Project.team_id == team_id)
            .order_by(Project.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        return await self.db.get(Project, project_id)

    async def create(self, data: dict) -> Project:
        obj = Project(**data)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def update(self, project: Project, data: dict) -> Project:
        for key, value in data.items():
            if value is not None:
                setattr(project, key, value)
        await self.db.flush()
        await self.db.refresh(project)
        return project

    async def delete(self, project: Project) -> bool:
        await self.db.delete(project)
        await self.db.flush()
        return True

    async def count_experiments(self, project_id: uuid.UUID) -> int:
        from app.models.experiment import Experiment
        result = await self.db.execute(
            select(func.count(Experiment.id)).where(
                Experiment.project_id == project_id
            )
        )
        return result.scalar_one() or 0


def get_project_repo(db: AsyncSession = Depends(get_db)) -> ProjectRepository:
    return ProjectRepository(db)
