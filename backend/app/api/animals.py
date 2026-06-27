"""
Animals API - thin routes for registry, matings, litters, cohorts & stats.
"""

import math
import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import AuthorizationException, ResourceNotFoundException, ValidationException
from app.models.animal import Animal
from app.models.animal_facility import Mating, Litter, Cohort
from app.models.user import User
from app.repositories.animal_repo import AnimalRepository, MatingRepository, LitterRepository, CohortRepository
from app.schemas.animal import (
    AnimalCreate, AnimalImportResult, AnimalListResponse, AnimalNoteCreate,
    AnimalResponse, AnimalStatsResponse, AnimalUpdate,
    CohortAddAnimalsRequest, CohortCreate, CohortDetailResponse,
    CohortListResponse, CohortResponse, CohortUpdate,
    ImportAnimal, LitterCreate, LitterDetailResponse,
    LitterListResponse, LitterResponse, LitterUpdate,
    MatingCreate, MatingListResponse, MatingResponse, MatingUpdate,
)

router = APIRouter(prefix="/api", tags=["animals"])

VALID_STATUSES = {"Vivant", "Euthanasie", "Decede", "Transfere", "Perdu", "Exclu", "Archive"}
VALID_TRACKING = {"Nouveau-ne", "A sevrer", "ID a attribuer", "Sevre", "A genotyper",
                  "Genotypage en cours", "Genotype confirme", "Disponible", "Reserve",
                  "En experience", "Suivi termine"}


def _animal_repo(db: AsyncSession = Depends(get_db)) -> AnimalRepository:
    return AnimalRepository(db)

def _mating_repo(db: AsyncSession = Depends(get_db)) -> MatingRepository:
    return MatingRepository(db)

def _litter_repo(db: AsyncSession = Depends(get_db)) -> LitterRepository:
    return LitterRepository(db)

def _cohort_repo(db: AsyncSession = Depends(get_db)) -> CohortRepository:
    return CohortRepository(db)


async def _get_animal(animal_id: uuid.UUID, repo: AnimalRepository = Depends(_animal_repo),
                      user: User = Depends(get_current_user)) -> Animal:
    animal = await repo.get_for_team(animal_id, user.team_id)
    if animal is None:
        raise ResourceNotFoundException("Animal")
    return animal

async def _get_mating(mating_id: uuid.UUID, repo: MatingRepository = Depends(_mating_repo),
                      user: User = Depends(get_current_user)) -> Mating:
    mating = await repo.get_for_team(mating_id, user.team_id)
    if mating is None:
        raise ResourceNotFoundException("Accouplement")
    return mating

async def _get_litter(litter_id: uuid.UUID, repo: LitterRepository = Depends(_litter_repo),
                      user: User = Depends(get_current_user)) -> Litter:
    litter = await repo.get_for_team(litter_id, user.team_id)
    if litter is None:
        raise ResourceNotFoundException("Portee")
    return litter

async def _get_cohort(cohort_id: uuid.UUID, repo: CohortRepository = Depends(_cohort_repo),
                      user: User = Depends(get_current_user)) -> Cohort:
    cohort = await repo.get_for_team(cohort_id, user.team_id)
    if cohort is None:
        raise ResourceNotFoundException("Cohorte")
    return cohort


# === Animals CRUD ===

@router.get("/animals", response_model=AnimalListResponse)
async def list_animals(
    search: str | None = Query(None), species: str | None = Query(None),
    status: str | None = Query(None), tracking_status: str | None = Query(None),
    show_archived: bool = Query(False), page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
    repo: AnimalRepository = Depends(_animal_repo), user: User = Depends(get_current_user),
) -> AnimalListResponse:
    items, total = await repo.list_animals(user.team_id, search=search, species=species,
        status=status, tracking_status=tracking_status, show_archived=show_archived, page=page, limit=limit)
    return AnimalListResponse(items=[AnimalResponse.model_validate(i) for i in items],
        total=total, page=page, pages=max(1, math.ceil(total / limit)), limit=limit)


@router.post("/animals", status_code=status.HTTP_201_CREATED, response_model=AnimalResponse)
async def create_animal(body: AnimalCreate, repo: AnimalRepository = Depends(_animal_repo),
                        user: User = Depends(get_current_user)) -> AnimalResponse:
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")
    data = body.model_dump()
    data["team_id"] = user.team_id
    data["created_by"] = user.id
    animal = await repo.create(data)
    await repo.append_history(animal, "created")
    return AnimalResponse.model_validate(animal)


@router.get("/animals/stats", response_model=AnimalStatsResponse)
async def get_animal_stats(repo: AnimalRepository = Depends(_animal_repo),
                           user: User = Depends(get_current_user)) -> AnimalStatsResponse:
    stats = await repo.get_stats(user.team_id)
    return AnimalStatsResponse(**stats)


@router.get("/animals/{animal_id}", response_model=AnimalResponse)
async def get_animal(animal: Animal = Depends(_get_animal)) -> AnimalResponse:
    return AnimalResponse.model_validate(animal)


@router.patch("/animals/{animal_id}", response_model=AnimalResponse)
async def update_animal(body: AnimalUpdate, repo: AnimalRepository = Depends(_animal_repo),
                        animal: Animal = Depends(_get_animal)) -> AnimalResponse:
    data = body.model_dump(exclude_unset=True)
    if not data:
        raise ValidationException("Aucun champ a modifier.")
    updated = await repo.update_with_history(animal, data)
    return AnimalResponse.model_validate(updated)


@router.delete("/animals/{animal_id}")
async def delete_animal(repo: AnimalRepository = Depends(_animal_repo),
                        animal: Animal = Depends(_get_animal)):
    await repo.delete(animal.id)
    return Response(status_code=204)


# === Animals Status ===

@router.patch("/animals/{animal_id}/status", response_model=AnimalResponse)
async def update_animal_status(body_model: AnimalUpdate, repo: AnimalRepository = Depends(_animal_repo),
                               animal: Animal = Depends(_get_animal)) -> AnimalResponse:
    data = body_model.model_dump(exclude_unset=True)
    if "status" not in data and "tracking_status" not in data:
        raise ValidationException("Le champ 'status' ou 'tracking_status' est requis.")
    if "status" in data and data["status"] not in VALID_STATUSES:
        raise ValidationException(f"Statut invalide: {', '.join(sorted(VALID_STATUSES))}")
    if "tracking_status" in data and data["tracking_status"] not in VALID_TRACKING:
        raise ValidationException(f"Statut suivi invalide: {', '.join(sorted(VALID_TRACKING))}")
    updated = await repo.update_with_history(animal, data)
    return AnimalResponse.model_validate(updated)


# === Animals Weaning ===

@router.post("/animals/{animal_id}/weaning", response_model=AnimalResponse)
async def wean_animal(repo: AnimalRepository = Depends(_animal_repo),
                      animal: Animal = Depends(_get_animal)) -> AnimalResponse:
    if animal.status != "Vivant":
        raise ValidationException("Seuls les animaux vivants peuvent etre sevres.")
    updated = await repo.update_with_history(animal, {"tracking_status": "Sevre"})
    return AnimalResponse.model_validate(updated)


# === Animals Team Notes ===

@router.post("/animals/{animal_id}/notes", status_code=status.HTTP_201_CREATED, response_model=AnimalResponse)
async def add_animal_note(body: AnimalNoteCreate, repo: AnimalRepository = Depends(_animal_repo),
                          animal: Animal = Depends(_get_animal),
                          user: User = Depends(get_current_user)) -> AnimalResponse:
    animal = await repo.add_note(animal, text=body.text, level=body.level, author=user.name, uid=user.id)
    return AnimalResponse.model_validate(animal)


@router.post("/animals/{animal_id}/notes/{note_time}/resolve", response_model=AnimalResponse)
async def resolve_animal_note(note_time: str, repo: AnimalRepository = Depends(_animal_repo),
                              animal: Animal = Depends(_get_animal)) -> AnimalResponse:
    animal = await repo.resolve_note(animal, note_time)
    return AnimalResponse.model_validate(animal)


# === Animals Import ===

@router.post("/animals/import", status_code=status.HTTP_201_CREATED, response_model=AnimalImportResult)
async def import_animals(body: list[ImportAnimal], repo: AnimalRepository = Depends(_animal_repo),
                         user: User = Depends(get_current_user)) -> AnimalImportResult:
    if not body:
        raise ValidationException("Aucun animal a importer.")
    items, errors = [], []
    for idx, item_data in enumerate(body):
        try:
            data = item_data.model_dump()
            data["team_id"] = user.team_id
            data["created_by"] = user.id
            items.append(data)
        except Exception as exc:
            errors.append(f"Ligne {idx + 1}: {exc}")
    imported = 0
    if items:
        imported = len(await repo.bulk_insert(items))
    return AnimalImportResult(imported=imported, errors=errors)


# === Animal Comments ===

@router.get("/animals/{animal_id}/comments", response_model=list[dict])
async def list_animal_comments(
    animal: Animal = Depends(_get_animal),
    db: AsyncSession = Depends(get_db),
):
    from app.models.animal_comment import AnimalComment
    from sqlalchemy import select as sa_select
    result = await db.execute(
        sa_select(AnimalComment).where(AnimalComment.animal_id == animal.id)
        .order_by(AnimalComment.created_at.asc())
    )
    comments = result.scalars().all()
    return [
        {
            "id": str(c.id),
            "animal_id": str(c.animal_id),
            "text": c.text,
            "created_by": str(c.created_by) if c.created_by else None,
            "created_at": c.created_at.isoformat(),
            "read_by": c.read_by or [],
        }
        for c in comments
    ]


@router.post("/animals/{animal_id}/comments", status_code=201, response_model=dict)
async def add_animal_comment(
    payload: dict,
    animal: Animal = Depends(_get_animal),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.animal_comment import AnimalComment
    text = payload.get("text", "").strip()
    if not text:
        raise ValidationException("El comentario no puede estar vacío")
    comment = AnimalComment(
        animal_id=animal.id,
        text=text,
        created_by=user.id,
        read_by=[str(user.id)],
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return {
        "id": str(comment.id),
        "animal_id": str(comment.animal_id),
        "text": comment.text,
        "created_by": str(comment.created_by) if comment.created_by else None,
        "created_at": comment.created_at.isoformat(),
        "read_by": comment.read_by or [],
    }


@router.delete("/animals/{animal_id}/comments/{comment_id}", status_code=204)
async def delete_animal_comment(
    comment_id: uuid.UUID,
    animal: Animal = Depends(_get_animal),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.animal_comment import AnimalComment
    from sqlalchemy import select as sa_select
    result = await db.execute(
        sa_select(AnimalComment).where(
            AnimalComment.id == comment_id,
            AnimalComment.animal_id == animal.id,
        )
    )
    comment = result.scalar_one_or_none()
    if comment is None:
        raise ResourceNotFoundException("Comentario")
    # Solo el autor o admin puede borrar
    if str(comment.created_by) != str(user.id) and not user.is_admin:
        raise AuthorizationException()
    await db.delete(comment)
    await db.commit()
    return Response(status_code=204)


@router.post("/animals/{animal_id}/comments/{comment_id}/read", status_code=200)
async def mark_animal_comment_read(
    comment_id: uuid.UUID,
    animal: Animal = Depends(_get_animal),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.animal_comment import AnimalComment
    from sqlalchemy import select as sa_select
    result = await db.execute(
        sa_select(AnimalComment).where(
            AnimalComment.id == comment_id,
            AnimalComment.animal_id == animal.id,
        )
    )
    comment = result.scalar_one_or_none()
    if comment is None:
        raise ResourceNotFoundException("Comentario")
    uid = str(user.id)
    if uid not in (comment.read_by or []):
        comment.read_by = list(comment.read_by or []) + [uid]
        db.add(comment)
        await db.commit()
    return {"ok": True}


# === Animal History ===

@router.get("/animals/{animal_id}/history", response_model=list[dict])
async def get_animal_history(
    animal: Animal = Depends(_get_animal),
):
    history = list(animal.history or [])
    history.sort(key=lambda e: e.get("time", ""), reverse=True)
    return history


@router.post("/animals/{animal_id}/history", status_code=201, response_model=dict)
async def add_animal_history_entry(
    payload: dict,
    animal: Animal = Depends(_get_animal),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    repo: AnimalRepository = Depends(_animal_repo),
):
    event = payload.get("event", "manual_note")
    note = payload.get("note", "")
    await repo.append_history(animal, event, field=note if note else None)
    await db.commit()
    return {"ok": True, "event": event}


# === Matings CRUD ===

@router.get("/matings", response_model=MatingListResponse)
async def list_matings(status: str | None = Query(None), page: int = Query(1, ge=1),
                       limit: int = Query(20, ge=1, le=100),
                       repo: MatingRepository = Depends(_mating_repo),
                       user: User = Depends(get_current_user)) -> MatingListResponse:
    items, total = await repo.list_for_team(user.team_id, status=status, page=page, limit=limit)
    return MatingListResponse(items=[MatingResponse.model_validate(i) for i in items],
        total=total, page=page, pages=max(1, math.ceil(total / limit)), limit=limit)


@router.post("/matings", status_code=status.HTTP_201_CREATED, response_model=MatingResponse)
async def create_mating(body: MatingCreate, repo: MatingRepository = Depends(_mating_repo),
                        user: User = Depends(get_current_user)) -> MatingResponse:
    data = body.model_dump()
    data["team_id"] = user.team_id
    data["created_by"] = user.id
    mating = await repo.create(data)
    return MatingResponse.model_validate(mating)


@router.get("/matings/{mating_id}", response_model=MatingResponse)
async def get_mating(mating: Mating = Depends(_get_mating)) -> MatingResponse:
    return MatingResponse.model_validate(mating)


@router.patch("/matings/{mating_id}", response_model=MatingResponse)
async def update_mating(body: MatingUpdate, repo: MatingRepository = Depends(_mating_repo),
                        mating: Mating = Depends(_get_mating)) -> MatingResponse:
    data = body.model_dump(exclude_unset=True)
    updated = await repo.update(mating.id, data)
    return MatingResponse.model_validate(updated)


@router.delete("/matings/{mating_id}")
async def delete_mating(repo: MatingRepository = Depends(_mating_repo),
                        mating: Mating = Depends(_get_mating)):
    await repo.delete(mating.id)
    return Response(status_code=204)


# === Litters CRUD ===

@router.get("/litters", response_model=LitterListResponse)
async def list_litters(page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
                       repo: LitterRepository = Depends(_litter_repo),
                       user: User = Depends(get_current_user)) -> LitterListResponse:
    items, total = await repo.list_for_team(user.team_id, page=page, limit=limit)
    return LitterListResponse(items=[LitterResponse.model_validate(i) for i in items],
        total=total, page=page, pages=max(1, math.ceil(total / limit)), limit=limit)


@router.post("/litters", status_code=status.HTTP_201_CREATED, response_model=LitterDetailResponse)
async def create_litter(body: LitterCreate, animal_repo: AnimalRepository = Depends(_animal_repo),
                        repo: LitterRepository = Depends(_litter_repo),
                        user: User = Depends(get_current_user)) -> LitterDetailResponse:
    data = body.model_dump()
    count = data.get("count", 0)
    data["team_id"] = user.team_id
    data["created_by"] = user.id
    litter = await repo.create(data)
    suffix = str(data.get("number") or str(litter.id)[:8])
    animals_created = []
    for idx in range(1, count + 1):
        adata = {"team_id": user.team_id, "litter_id": litter.id, "species": data.get("species"),
                 "lineage": data.get("lineage"), "colony": data.get("colony"),
                 "generation": data.get("generation"), "cage": data.get("cage"),
                 "dob_approx": data.get("dob_approx", False), "birth_date": data.get("dob"),
                 "tmp_id": f"L{suffix}-{idx}", "tracking_status": "Nouveau-ne", "created_by": user.id}
        animal = await animal_repo.create(adata)
        await animal_repo.append_history(animal, "created", field="via_litter",
                                         old_value=None, new_value=str(litter.id))
        animals_created.append(animal)
    result = LitterDetailResponse.model_validate(litter)
    result.animals = [AnimalResponse.model_validate(a) for a in animals_created]
    return result


@router.get("/litters/{litter_id}", response_model=LitterDetailResponse)
async def get_litter(repo: LitterRepository = Depends(_litter_repo),
                     litter: Litter = Depends(_get_litter),
                     user: User = Depends(get_current_user)) -> LitterDetailResponse:
    animals = await repo.get_litter_animals(litter.id, user.team_id)
    result = LitterDetailResponse.model_validate(litter)
    result.animals = [AnimalResponse.model_validate(a) for a in animals]
    return result


@router.patch("/litters/{litter_id}", response_model=LitterResponse)
async def update_litter(body: LitterUpdate, repo: LitterRepository = Depends(_litter_repo),
                        litter: Litter = Depends(_get_litter)) -> LitterResponse:
    data = body.model_dump(exclude_unset=True)
    updated = await repo.update(litter.id, data)
    return LitterResponse.model_validate(updated)


@router.delete("/litters/{litter_id}")
async def delete_litter(repo: LitterRepository = Depends(_litter_repo),
                        litter: Litter = Depends(_get_litter)):
    await repo.delete(litter.id)
    return Response(status_code=204)


# === Cohorts CRUD ===

@router.get("/cohorts", response_model=CohortListResponse)
async def list_cohorts(status: str | None = Query(None), page: int = Query(1, ge=1),
                       limit: int = Query(20, ge=1, le=100),
                       repo: CohortRepository = Depends(_cohort_repo),
                       user: User = Depends(get_current_user)) -> CohortListResponse:
    items, total = await repo.list_for_team(user.team_id, status=status, page=page, limit=limit)
    return CohortListResponse(items=[CohortResponse.model_validate(i) for i in items],
        total=total, page=page, pages=max(1, math.ceil(total / limit)), limit=limit)


@router.post("/cohorts", status_code=status.HTTP_201_CREATED, response_model=CohortResponse)
async def create_cohort(body: CohortCreate, repo: CohortRepository = Depends(_cohort_repo),
                        user: User = Depends(get_current_user)) -> CohortResponse:
    data = body.model_dump()
    data["team_id"] = user.team_id
    data["created_by"] = user.id
    cohort = await repo.create(data)
    return CohortResponse.model_validate(cohort)


@router.get("/cohorts/{cohort_id}", response_model=CohortDetailResponse)
async def get_cohort(repo: CohortRepository = Depends(_cohort_repo),
                     cohort: Cohort = Depends(_get_cohort),
                     user: User = Depends(get_current_user)) -> CohortDetailResponse:
    animals = await repo.get_cohort_animals(cohort.id, user.team_id)
    count = await repo.get_cohort_animal_count(cohort.id)
    result = CohortDetailResponse.model_validate(cohort)
    result.animals = [AnimalResponse.model_validate(a) for a in animals]
    result.animal_count = count
    return result


@router.patch("/cohorts/{cohort_id}", response_model=CohortResponse)
async def update_cohort(body: CohortUpdate, repo: CohortRepository = Depends(_cohort_repo),
                        cohort: Cohort = Depends(_get_cohort)) -> CohortResponse:
    data = body.model_dump(exclude_unset=True)
    updated = await repo.update(cohort.id, data)
    return CohortResponse.model_validate(updated)


@router.delete("/cohorts/{cohort_id}")
async def delete_cohort(repo: CohortRepository = Depends(_cohort_repo),
                        cohort: Cohort = Depends(_get_cohort)):
    await repo.delete(cohort.id)
    return Response(status_code=204)


# === Cohort Animal Management ===

@router.post("/cohorts/{cohort_id}/animals", status_code=status.HTTP_201_CREATED, response_model=CohortDetailResponse)
async def add_animals_to_cohort(body: CohortAddAnimalsRequest,
                                cohort_repo: CohortRepository = Depends(_cohort_repo),
                                animal_repo: AnimalRepository = Depends(_animal_repo),
                                cohort: Cohort = Depends(_get_cohort),
                                user: User = Depends(get_current_user)) -> CohortDetailResponse:
    for aid in body.animal_ids:
        if await animal_repo.get_for_team(aid, user.team_id) is None:
            raise ValidationException(f"Animal {aid} introuvable dans votre equipe.")
    await cohort_repo.add_animals_to_cohort(cohort.id, body.animal_ids)
    animals = await cohort_repo.get_cohort_animals(cohort.id, user.team_id)
    result = CohortDetailResponse.model_validate(cohort)
    result.animals = [AnimalResponse.model_validate(a) for a in animals]
    result.animal_count = len(animals)
    return result


@router.delete("/cohorts/{cohort_id}/animals/{animal_id}")
async def remove_animal_from_cohort(animal_id: uuid.UUID,
                                    cohort_repo: CohortRepository = Depends(_cohort_repo),
                                    cohort: Cohort = Depends(_get_cohort),
                                    user: User = Depends(get_current_user)):
    if not await cohort_repo.remove_animal_from_cohort(cohort.id, animal_id):
        raise ResourceNotFoundException("Animal dans la cohorte")
    return Response(status_code=204)
