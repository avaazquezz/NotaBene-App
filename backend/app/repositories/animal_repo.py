"""
Repository layer for animals, matings, litters, and cohorts.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.animal import Animal
from app.models.animal_facility import Mating, Litter, Cohort, CohortAnimal
from app.repositories.base import BaseRepository


def _ilike_any(search: str, *columns) -> Any:
    parts = [c.ilike(f"%{search}%") for c in columns]
    return or_(*parts) if parts else False


class AnimalRepository(BaseRepository[Animal]):

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Animal, db)

    async def list_animals(
        self, team_id: uuid.UUID, *,
        search: str | None = None,
        species: str | None = None,
        status: str | None = None,
        tracking_status: str | None = None,
        show_archived: bool = False,
        page: int = 1, limit: int = 20,
    ) -> tuple[list[Animal], int]:
        query = select(Animal).where(Animal.team_id == team_id)
        if not show_archived:
            query = query.where(Animal.status != "Archive")
        if species:
            query = query.where(Animal.species == species)
        if status:
            query = query.where(Animal.status == status)
        if tracking_status:
            query = query.where(Animal.tracking_status == tracking_status)
        if search:
            query = query.where(_ilike_any(
                search, Animal.animal_id, Animal.tmp_id, Animal.species,
                Animal.genotype, Animal.lineage, Animal.colony,
                Animal.cage, Animal.notes,
            ))
        count_sub = query.subquery()
        total = await self.db.scalar(select(func.count()).select_from(count_sub))
        skip = (page - 1) * limit
        result = await self.db.execute(
            query.order_by(Animal.created_at.desc()).offset(skip).limit(limit),
        )
        return list(result.scalars().all()), total or 0

    async def get_for_team(self, animal_id: uuid.UUID, team_id: uuid.UUID) -> Animal | None:
        result = await self.db.execute(
            select(Animal).where(and_(Animal.id == animal_id, Animal.team_id == team_id))
        )
        return result.scalar_one_or_none()

    async def add_note(self, animal: Animal, text: str, level: str, author: str, uid: uuid.UUID) -> Animal:
        note = {"time": datetime.now(timezone.utc).isoformat(), "author": author, "uid": str(uid),
                "level": level, "text": text, "status": "active"}
        notes = list(animal.team_notes) if animal.team_notes else []
        notes.append(note)
        animal.team_notes = notes
        self.db.add(animal)
        await self.db.flush()
        return animal

    async def resolve_note(self, animal: Animal, note_time: str) -> Animal:
        notes = list(animal.team_notes) if animal.team_notes else []
        for note in notes:
            if note.get("time") == note_time and note.get("status") == "active":
                note["status"] = "resolved"
        animal.team_notes = notes
        self.db.add(animal)
        await self.db.flush()
        return animal

    async def append_history(self, animal: Animal, event: str, field: str | None = None,
                             old_value: Any = None, new_value: Any = None) -> Animal:
        entry = {"time": datetime.now(timezone.utc).isoformat(), "event": event}
        if field:
            entry["field"] = field
        if old_value is not None:
            entry["old"] = str(old_value) if old_value is not None else None
        if new_value is not None:
            entry["new"] = str(new_value) if new_value is not None else None
        history = list(animal.history) if animal.history else []
        history.append(entry)
        animal.history = history
        self.db.add(animal)
        await self.db.flush()
        return animal

    async def update_with_history(self, animal: Animal, data: dict[str, Any]) -> Animal | None:
        tracked = ["status", "tracking_status", "species", "sex", "genotype",
                   "lineage", "colony", "cage", "birth_date", "animal_id",
                   "father", "mother", "notes", "usage", "project"]
        for field in tracked:
            if field in data:
                old_val = getattr(animal, field, None)
                new_val = data[field]
                if old_val != new_val:
                    await self.append_history(animal, f"{field}_updated", field=field,
                                              old_value=old_val, new_value=new_val)
        for key, value in data.items():
            if hasattr(animal, key):
                setattr(animal, key, value)
        self.db.add(animal)
        await self.db.flush()
        return animal

    async def bulk_insert(self, items: list[dict[str, Any]]) -> list[Animal]:
        objs = [Animal(**data) for data in items]
        self.db.add_all(objs)
        await self.db.flush()
        return objs

    async def get_stats(self, team_id: uuid.UUID) -> dict[str, Any]:
        total = await self.db.scalar(select(func.count()).where(Animal.team_id == team_id)) or 0
        vivants = await self.db.scalar(select(func.count()).where(and_(Animal.team_id == team_id, Animal.status == "Vivant"))) or 0
        euth = await self.db.scalar(select(func.count()).where(and_(Animal.team_id == team_id, Animal.status == "Euthanasie"))) or 0
        dec = await self.db.scalar(select(func.count()).where(and_(Animal.team_id == team_id, Animal.status == "Decede"))) or 0
        trans = await self.db.scalar(select(func.count()).where(and_(Animal.team_id == team_id, Animal.status == "Transfere"))) or 0
        en_exp = await self.db.scalar(select(func.count()).where(and_(Animal.team_id == team_id, Animal.tracking_status == "En experience"))) or 0
        sev = await self.db.scalar(select(func.count()).where(and_(Animal.team_id == team_id, Animal.tracking_status == "A sevrer"))) or 0
        genot = await self.db.scalar(select(func.count()).where(and_(Animal.team_id == team_id, Animal.tracking_status == "A genotyper"))) or 0
        act_mat = await self.db.scalar(select(func.count()).where(and_(Mating.team_id == team_id, Mating.status == "active"))) or 0
        act_coh = await self.db.scalar(select(func.count()).where(and_(Cohort.team_id == team_id, Cohort.status == "actif"))) or 0
        all_animals = await self.db.execute(select(Animal).where(Animal.team_id == team_id))
        notes_crit = 0
        for a in all_animals.scalars().all():
            for note in (a.team_notes or []):
                if note.get("level") == "critique" and note.get("status") == "active":
                    notes_crit += 1
        async def _cnt(col):
            r = await self.db.execute(select(col, func.count()).where(and_(Animal.team_id == team_id, col.isnot(None))).group_by(col))
            return {row[0]: row[1] for row in r.all() if row[0]}
        return {"total": total, "vivants": vivants, "euthanasies": euth, "decedes": dec, "transferes": trans,
                "en_experience": en_exp, "a_sevrer": sev, "a_genotyper": genot,
                "notes_critiques_actives": notes_crit, "active_matings": act_mat, "active_cohorts": act_coh,
                "by_status": await _cnt(Animal.status), "by_tracking": await _cnt(Animal.tracking_status),
                "by_lineage": await _cnt(Animal.lineage), "by_usage": await _cnt(Animal.usage),
                "by_species": await _cnt(Animal.species)}


class MatingRepository(BaseRepository[Mating]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Mating, db)

    async def list_for_team(self, team_id: uuid.UUID, *, status: str | None = None,
                            page: int = 1, limit: int = 20) -> tuple[list[Mating], int]:
        query = select(Mating).where(Mating.team_id == team_id)
        if status:
            query = query.where(Mating.status == status)
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        skip = (page - 1) * limit
        result = await self.db.execute(query.order_by(Mating.created_at.desc()).offset(skip).limit(limit))
        return list(result.scalars().all()), total or 0

    async def get_for_team(self, mating_id: uuid.UUID, team_id: uuid.UUID) -> Mating | None:
        result = await self.db.execute(select(Mating).where(and_(Mating.id == mating_id, Mating.team_id == team_id)))
        return result.scalar_one_or_none()


class LitterRepository(BaseRepository[Litter]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Litter, db)

    async def list_for_team(self, team_id: uuid.UUID, *, page: int = 1, limit: int = 20) -> tuple[list[Litter], int]:
        query = select(Litter).where(Litter.team_id == team_id)
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        skip = (page - 1) * limit
        result = await self.db.execute(query.order_by(Litter.created_at.desc()).offset(skip).limit(limit))
        return list(result.scalars().all()), total or 0

    async def get_for_team(self, litter_id: uuid.UUID, team_id: uuid.UUID) -> Litter | None:
        result = await self.db.execute(select(Litter).where(and_(Litter.id == litter_id, Litter.team_id == team_id)))
        return result.scalar_one_or_none()

    async def get_litter_animals(self, litter_id: uuid.UUID, team_id: uuid.UUID) -> list[Animal]:
        result = await self.db.execute(
            select(Animal).where(and_(Animal.litter_id == litter_id, Animal.team_id == team_id)).order_by(Animal.tmp_id)
        )
        return list(result.scalars().all())


class CohortRepository(BaseRepository[Cohort]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Cohort, db)

    async def list_for_team(self, team_id: uuid.UUID, *, status: str | None = None,
                            page: int = 1, limit: int = 20) -> tuple[list[Cohort], int]:
        query = select(Cohort).where(Cohort.team_id == team_id)
        if status:
            query = query.where(Cohort.status == status)
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        skip = (page - 1) * limit
        result = await self.db.execute(query.order_by(Cohort.name.asc()).offset(skip).limit(limit))
        return list(result.scalars().all()), total or 0

    async def get_for_team(self, cohort_id: uuid.UUID, team_id: uuid.UUID) -> Cohort | None:
        result = await self.db.execute(select(Cohort).where(and_(Cohort.id == cohort_id, Cohort.team_id == team_id)))
        return result.scalar_one_or_none()

    async def get_cohort_animals(self, cohort_id: uuid.UUID, team_id: uuid.UUID) -> list[Animal]:
        result = await self.db.execute(
            select(Animal).join(CohortAnimal, CohortAnimal.animal_id == Animal.id)
            .where(and_(CohortAnimal.cohort_id == cohort_id, Animal.team_id == team_id))
            .order_by(Animal.tmp_id)
        )
        return list(result.scalars().all())

    async def add_animals_to_cohort(self, cohort_id: uuid.UUID, animal_ids: list[uuid.UUID]) -> int:
        existing = await self.db.execute(select(CohortAnimal.animal_id).where(CohortAnimal.cohort_id == cohort_id))
        existing_ids = {row[0] for row in existing.all()}
        added = 0
        for aid in animal_ids:
            if aid not in existing_ids:
                self.db.add(CohortAnimal(cohort_id=cohort_id, animal_id=aid))
                added += 1
        await self.db.flush()
        return added

    async def remove_animal_from_cohort(self, cohort_id: uuid.UUID, animal_id: uuid.UUID) -> bool:
        ca = await self.db.get(CohortAnimal, {"cohort_id": cohort_id, "animal_id": animal_id})
        if ca is None:
            return False
        await self.db.delete(ca)
        await self.db.flush()
        return True

    async def get_cohort_animal_count(self, cohort_id: uuid.UUID) -> int:
        return await self.db.scalar(select(func.count()).where(CohortAnimal.cohort_id == cohort_id)) or 0
