"""
Protocols API — thin routes delegating to ProtocolRepository.

Branch 9 endpoints:
  GET    /api/protocols              — paginated list
  POST   /api/protocols              — create
  GET    /api/protocols/categories   — distinct categories for team
  GET    /api/protocols/tags         — distinct tags for team
  GET    /api/protocols/{id}         — get single
  PATCH  /api/protocols/{id}         — update
  DELETE /api/protocols/{id}         — delete
  POST   /api/protocols/{id}/archive — toggle archive flag
  POST   /api/protocols/{id}/duplicate — clone with "(Copie)" suffix
  POST   /api/protocols/{id}/link    — link to experiment + bump usage_count
  POST   /api/protocols/import       — bulk import

Follows DEVELOPMENT_GUIDE.md Section 11.1 (thin routes).
"""

import math
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import (
    AuthorizationException,
    ResourceNotFoundException,
    ValidationException,
)
from app.models.experiment import Experiment
from app.models.protocol import Protocol
from app.models.user import User
from app.repositories.protocol_repo import ProtocolRepository
from app.schemas.protocol import (
    ProtocolCreate,
    ProtocolImportItem,
    ProtocolImportResult,
    ProtocolLinkRequest,
    ProtocolOut,
    ProtocolPaginated,
    ProtocolSummary,
    ProtocolUpdate,
)

router = APIRouter(prefix="/api/protocols", tags=["protocols"])


# ── Dependency helpers ────────────────────────────────────────────────────────

def _repo(db: AsyncSession = Depends(get_db)) -> ProtocolRepository:
    return ProtocolRepository(db)


async def _get_protocol(
    protocol_id: uuid.UUID,
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
) -> Protocol:
    """Fetch a protocol scoped to the current user's team; raise 404 if absent."""
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")
    proto = await repo.get_for_team(protocol_id, user.team_id)
    if proto is None:
        raise ResourceNotFoundException("Protocole introuvable.")
    return proto


# ══════════════════════════════════════════════════════════════════════════════
# Metadata endpoints (must come BEFORE /{protocol_id} to avoid route shadowing)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/categories", response_model=list[str])
async def list_categories(
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
) -> list[str]:
    """Return distinct protocol categories used by this team."""
    if user.team_id is None:
        return []
    return await repo.get_categories(user.team_id)


@router.get("/tags", response_model=list[str])
async def list_tags(
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
) -> list[str]:
    """Return distinct tags used across all protocols for this team."""
    if user.team_id is None:
        return []
    return await repo.get_all_tags(user.team_id)


# ══════════════════════════════════════════════════════════════════════════════
# CRUD
# ══════════════════════════════════════════════════════════════════════════════

@router.get("", response_model=ProtocolPaginated)
async def list_protocols(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: str | None = Query(None, max_length=200),
    category: str | None = Query(None, max_length=255),
    tags: list[str] | None = Query(None),
    archived: bool = Query(False),
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
) -> ProtocolPaginated:
    """Paginated, filterable list of protocols for the current team."""
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    skip = (page - 1) * limit
    items, total = await repo.list_for_team(
        user.team_id,
        category=category,
        search=search,
        tags=tags,
        archived=archived,
        skip=skip,
        limit=limit,
    )
    return ProtocolPaginated(
        items=[ProtocolSummary.model_validate(p) for p in items],
        total=total,
        page=page,
        pages=max(1, math.ceil(total / limit)),
        limit=limit,
    )


@router.post("", response_model=ProtocolOut, status_code=status.HTTP_201_CREATED)
async def create_protocol(
    body: ProtocolCreate,
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProtocolOut:
    """Create a new protocol scoped to the current team."""
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    proto = await repo.create({
        "team_id": user.team_id,
        "created_by": user.id,
        **body.model_dump(),
    })
    await db.commit()
    await db.refresh(proto)
    return ProtocolOut.model_validate(proto)


@router.get("/{protocol_id}", response_model=ProtocolOut)
async def get_protocol(
    proto: Protocol = Depends(_get_protocol),
) -> ProtocolOut:
    """Fetch a single protocol by ID (team-scoped)."""
    return ProtocolOut.model_validate(proto)


@router.patch("/{protocol_id}", response_model=ProtocolOut)
async def update_protocol(
    body: ProtocolUpdate,
    proto: Protocol = Depends(_get_protocol),
    repo: ProtocolRepository = Depends(_repo),
    db: AsyncSession = Depends(get_db),
) -> ProtocolOut:
    """Partial update — only supplied fields are changed."""
    data = body.model_dump(exclude_unset=True)
    if not data:
        raise ValidationException("Aucun champ à mettre à jour.")

    updated = await repo.update(proto.id, data)
    await db.commit()
    await db.refresh(updated)
    return ProtocolOut.model_validate(updated)


@router.delete("/{protocol_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_protocol(
    proto: Protocol = Depends(_get_protocol),
    repo: ProtocolRepository = Depends(_repo),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Permanently delete a protocol."""
    await repo.delete(proto.id)
    await db.commit()


# ══════════════════════════════════════════════════════════════════════════════
# Actions
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/{protocol_id}/archive", response_model=ProtocolOut)
async def toggle_archive(
    proto: Protocol = Depends(_get_protocol),
    repo: ProtocolRepository = Depends(_repo),
    db: AsyncSession = Depends(get_db),
) -> ProtocolOut:
    """Toggle the archived flag on a protocol."""
    updated = await repo.toggle_archive(proto)
    await db.commit()
    await db.refresh(updated)
    return ProtocolOut.model_validate(updated)


@router.post("/{protocol_id}/duplicate", response_model=ProtocolOut, status_code=status.HTTP_201_CREATED)
async def duplicate_protocol(
    proto: Protocol = Depends(_get_protocol),
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProtocolOut:
    """Clone a protocol with '(Copie)' appended to the name."""
    copy = await repo.duplicate(proto, user.id)
    await db.commit()
    await db.refresh(copy)
    return ProtocolOut.model_validate(copy)


@router.post("/{protocol_id}/link", response_model=ProtocolOut)
async def link_to_experiment(
    body: ProtocolLinkRequest,
    proto: Protocol = Depends(_get_protocol),
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProtocolOut:
    """Link this protocol to an experiment and increment its usage_count.

    The experiment must belong to the same team.
    """
    result = await db.execute(
        select(Experiment).where(
            and_(
                Experiment.id == body.experiment_id,
                Experiment.team_id == user.team_id,
            )
        )
    )
    experiment = result.scalar_one_or_none()
    if experiment is None:
        raise ResourceNotFoundException("Expérience introuvable.")

    from datetime import datetime, timezone

    # Link experiment → protocol
    experiment.linked_protocol_id = proto.id
    experiment.linked_protocol_name = proto.name

    # OLA-1 Tarea 3: save immutable snapshot of protocol at time of linking
    experiment.protocol_snapshot = {
        "id": str(proto.id),
        "name": proto.name,
        "category": proto.category,
        "description": proto.description,
        "steps": proto.steps,
        "reagents": proto.reagents,
        "conditions": proto.conditions,
        "recommended_reagents": list(proto.recommended_reagents or []),
        "recommended_antibodies": list(proto.recommended_antibodies or []),
        "experimental_conditions": proto.experimental_conditions,
        "snapshotted_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(experiment)

    # Increment usage counter atomically
    await repo.increment_usage(proto.id)
    await db.commit()
    await db.refresh(proto)
    return ProtocolOut.model_validate(proto)


# ══════════════════════════════════════════════════════════════════════════════
# Protocol usage — list experiments linked to this protocol
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/{protocol_id}/experiments")
async def get_protocol_experiments(
    proto: Protocol = Depends(_get_protocol),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Return all experiments that have this protocol linked (same team)."""
    result = await db.execute(
        select(Experiment).where(
            and_(
                Experiment.linked_protocol_id == proto.id,
                Experiment.team_id == user.team_id,
            )
        ).order_by(Experiment.created_at.desc())
    )
    experiments = result.scalars().all()
    return [
        {
            "id": str(e.id),
            "title": e.title,
            "status": e.status,
            "created_by": str(e.created_by) if e.created_by else None,
            "created_at": e.created_at.isoformat(),
            "project_name": e.project_name,
        }
        for e in experiments
    ]


# ══════════════════════════════════════════════════════════════════════════════
# Bulk import
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/import", response_model=ProtocolImportResult, status_code=status.HTTP_201_CREATED)
async def import_protocols(
    items: list[ProtocolImportItem],
    repo: ProtocolRepository = Depends(_repo),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProtocolImportResult:
    """Bulk-import protocols from a JSON array.

    Rows with a missing name are skipped and reported in ``errors``.
    """
    if user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    if len(items) > 500:
        raise ValidationException("Maximum 500 protocoles par import.")

    raw = [item.model_dump() for item in items]
    imported, errors = await repo.bulk_create(user.team_id, user.id, raw)
    skipped = len(items) - imported
    await db.commit()

    return ProtocolImportResult(imported=imported, skipped=skipped, errors=errors)
