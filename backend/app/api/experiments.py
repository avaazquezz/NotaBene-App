"""
Experiment & Project endpoints — thin routes.

Branch 6: Full CRUD experiments with steps, notes, comments, photos,
products (BOM), animals, figures, and WebSocket broadcasts.
"""

import json
import logging
import re
import uuid
from datetime import datetime, timezone

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, File, Response, UploadFile, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, get_team_member
from app.core.exceptions import (
    AuthorizationException,
    ResourceNotFoundException,
    ValidationException,
)
from app.models.experiment import Experiment
from app.models.project import Project
from app.models.user import User
from app.repositories.experiment_repo import ExperimentRepository, get_experiment_repo
from app.repositories.project_repo import ProjectRepository, get_project_repo
from app.schemas.experiment import (
    AnimalsUpdate,
    CommentCreate,
    ExperimentCreate,
    ExperimentListResponse,
    ExperimentResponse,
    ExperimentUpdate,
    ExpNoteResponse,
    ExpStepResponse,
    FiguresUpdate,
    NoteCreate,
    NoteUpdate,
    ProductsUpdate,
    StatusChangeRequest,
    StepCreate,
)
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.minio_service import (
    ALLOWED_EXTENSIONS,
    PHOTO_EXTENSIONS,
    MinIOService,
    validate_file_upload,
)

project_router = APIRouter(prefix="/api/projects", tags=["projects"])
experiment_router = APIRouter(prefix="/api/experiments", tags=["experiments"])


async def _publish_exp_event(exp_id: uuid.UUID, event: dict) -> None:
    try:
        r = aioredis.from_url(settings.REDIS_URL)
        await r.publish(f"exp:{exp_id}", json.dumps(event, default=str))
        await r.close()
    except Exception as exc:
        logger.warning("Redis publish failed for exp %s: %s", exp_id, exc)


def _minio() -> MinIOService:
    from app.main import app
    svc = getattr(app.state, "minio", None)
    if svc is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Service de stockage indisponible.")
    return svc


_MENTION_RE = re.compile(r"@(\S+)")


async def _parse_and_resolve_mentions(
    db: AsyncSession, team_id: uuid.UUID, text: str,
) -> list[str]:
    names = _MENTION_RE.findall(text)
    if not names:
        return []
    from app.models.user import User as U
    result = await db.execute(select(U.id).where(U.team_id == team_id, U.name.in_(names)))
    return [str(r[0]) for r in result.all()]


async def _get_experiment_for_team(
    exp_id: uuid.UUID, team_id: uuid.UUID, repo: ExperimentRepository,
) -> Experiment:
    exp = await repo.get_by_id(exp_id)
    if exp is None or exp.team_id != team_id:
        raise ResourceNotFoundException("Experience introuvable.")
    return exp


async def _get_project_for_team(
    project_id: uuid.UUID, team_id: uuid.UUID, repo: ProjectRepository,
) -> Project:
    proj = await repo.get_by_id(project_id)
    if proj is None or proj.team_id != team_id:
        raise ResourceNotFoundException("Projet introuvable.")
    return proj


def _build_history_diff(old: Experiment, new_data: dict, author: str) -> list[str]:
    track_fields = {
        "title": "Titre", "type": "Type", "goal": "Objectif",
        "status": "Statut", "tags": "Tags",
    }
    diffs: list[str] = []
    for field, label in track_fields.items():
        old_val = getattr(old, field, None)
        new_val = new_data.get(field)
        if new_val is not None and str(old_val) != str(new_val):
            diffs.append(f"{label}: '{old_val}' \u2192 '{new_val}'")
    return diffs


# === PROJECTS ===

@project_router.get("", response_model=ProjectListResponse)
async def list_projects(
    repo: ProjectRepository = Depends(get_project_repo),
    user: User = Depends(get_team_member),
) -> ProjectListResponse:
    projects = await repo.list_by_team(user.team_id)
    items: list[ProjectResponse] = []
    for p in projects:
        count = await repo.count_experiments(p.id)
        resp = ProjectResponse.model_validate(p)
        resp.experiment_count = count
        items.append(resp)
    return ProjectListResponse(items=items, total=len(items))


@project_router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectResponse)
async def create_project(
    body: ProjectCreate,
    repo: ProjectRepository = Depends(get_project_repo),
    user: User = Depends(get_team_member),
) -> ProjectResponse:
    data = body.model_dump()
    data["team_id"] = user.team_id
    data["created_by"] = user.id
    proj = await repo.create(data)
    resp = ProjectResponse.model_validate(proj)
    resp.experiment_count = 0
    return resp


@project_router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    body: ProjectUpdate,
    repo: ProjectRepository = Depends(get_project_repo),
    user: User = Depends(get_team_member),
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    proj = await _get_project_for_team(project_id, user.team_id, repo)
    data = body.model_dump(exclude_unset=True)
    old_name = proj.name
    updated = await repo.update(proj, data)

    if "name" in data and data["name"] != old_name:
        from app.models.experiment import Experiment as E
        result = await db.execute(select(E).where(E.project_id == project_id))
        for exp in result.scalars().all():
            exp.project_name = data["name"]

    count = await repo.count_experiments(project_id)
    resp = ProjectResponse.model_validate(updated)
    resp.experiment_count = count
    return resp


@project_router.delete("/{project_id}")
async def delete_project(
    project_id: uuid.UUID,
    repo: ProjectRepository = Depends(get_project_repo),
    user: User = Depends(get_team_member),
    db: AsyncSession = Depends(get_db),
):
    proj = await _get_project_for_team(project_id, user.team_id, repo)
    from app.models.experiment import Experiment as E
    result = await db.execute(select(E).where(E.project_id == project_id))
    for exp in result.scalars().all():
        exp.project_id = None
        exp.project_name = ""
    await repo.delete(proj)
    await db.commit()
    return Response(status_code=204)


# === EXPERIMENTS CRUD ===

@experiment_router.get("", response_model=ExperimentListResponse)
async def list_experiments(
    project_id: uuid.UUID | None = Query(None),
    status: str | None = Query(None),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentListResponse:
    result = await repo.list_filtered(
        user.team_id, project_id=project_id, status=status,
        search=search, page=page, limit=limit,
    )
    return ExperimentListResponse(**result)


@experiment_router.post("", status_code=status.HTTP_201_CREATED, response_model=ExperimentResponse)
async def create_experiment(
    body: ExperimentCreate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentResponse:
    data = body.model_dump()
    steps_data = data.pop("steps", [])

    data["team_id"] = user.team_id
    data["created_by"] = user.id
    data["history"] = [{
        "event": "created",
        "date": datetime.now(timezone.utc).isoformat(),
        "author": user.name,
    }]

    if data.get("project_id"):
        proj_repo = ProjectRepository(repo.db)
        proj = await proj_repo.get_by_id(data["project_id"])
        if proj and proj.team_id == user.team_id:
            data["project_name"] = proj.name

    # OLA-1 Tarea 3: save immutable protocol snapshot if protocol linked at creation
    linked_proto_id = data.pop("linked_protocol_id", None)
    if linked_proto_id:
        from app.models.protocol import Protocol as ProtocolModel
        result = await repo.db.execute(
            select(ProtocolModel).where(
                ProtocolModel.id == linked_proto_id,
                ProtocolModel.team_id == user.team_id,
            )
        )
        proto = result.scalar_one_or_none()
        if proto:
            data["linked_protocol_id"] = proto.id
            data["linked_protocol_name"] = proto.name
            data["protocol_snapshot"] = {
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

    exp = await repo.create(data)

    for idx, step in enumerate(steps_data):
        await repo.add_step(exp.id, {
            "step_order": step.get("step_order", idx),
            "description": step.get("description", ""),
        })

    full = await repo.get_full(exp.id)
    return ExperimentResponse.model_validate(full)


@experiment_router.get("/{exp_id}", response_model=ExperimentResponse)
async def get_experiment(
    exp_id: uuid.UUID,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentResponse:
    exp = await repo.get_full(exp_id)
    if exp is None or exp.team_id != user.team_id:
        raise ResourceNotFoundException("Experience introuvable.")

    resp = ExperimentResponse.model_validate(exp)
    try:
        minio = _minio()
        for f in resp.files:
            f.url = await minio.get_presigned_url(f.minio_key)
        for p in resp.photos:
            p["url"] = await minio.get_presigned_url(p["minio_key"])
    except Exception:
        pass
    return resp


@experiment_router.patch("/{exp_id}", response_model=ExperimentResponse)
async def update_experiment(
    exp_id: uuid.UUID,
    body: ExperimentUpdate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentResponse:
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    data = body.model_dump(exclude_unset=True)

    diffs = _build_history_diff(exp, data, user.name)
    if diffs:
        current_history = list(exp.history or [])
        current_history.append({
            "event": " | ".join(diffs),
            "date": datetime.now(timezone.utc).isoformat(),
            "author": user.name,
        })
        data["history"] = current_history

    if "status" in data and data["status"] != exp.status:
        await _publish_exp_event(exp_id, {
            "event": "status_changed",
            "data": {"status": data["status"], "previous": exp.status},
        })

    await repo.update(exp, data)
    full = await repo.get_full(exp_id)
    return ExperimentResponse.model_validate(full)


@experiment_router.delete("/{exp_id}")
async def delete_experiment(
    exp_id: uuid.UUID,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
):
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    try:
        minio = _minio()
        for f in exp.files or []:
            try: await minio.delete(f.minio_key)
            except Exception: pass
        for p in exp.photos or []:
            try: await minio.delete(p.get("minio_key", ""))
            except Exception: pass
    except Exception:
        pass
    await repo.delete(exp)
    return Response(status_code=204)


@experiment_router.patch("/{exp_id}/status", response_model=ExperimentResponse)
async def change_experiment_status(
    exp_id: uuid.UUID,
    body: StatusChangeRequest,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentResponse:
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)

    allowed_statuses = {"Planifiee", "En cours", "Terminee", "Suspendue"}
    if body.status not in allowed_statuses:
        raise ValidationException(
            f"Statut invalide. Autoris\u00e9s: {', '.join(sorted(allowed_statuses))}"
        )

    old_status = exp.status
    exp.status = body.status

    current_history = list(exp.history or [])
    current_history.append({
        "event": f"Statut: '{old_status}' \u2192 '{body.status}'",
        "date": datetime.now(timezone.utc).isoformat(),
        "author": user.name,
    })
    exp.history = current_history

    await repo.update(exp, {"status": body.status, "history": current_history})

    await _publish_exp_event(exp_id, {
        "event": "status_changed",
        "data": {"status": body.status, "previous": old_status},
    })

    full = await repo.get_full(exp_id)
    return ExperimentResponse.model_validate(full)


# === STEPS ===

@experiment_router.post("/{exp_id}/steps", status_code=status.HTTP_201_CREATED, response_model=ExpStepResponse)
async def add_step(
    exp_id: uuid.UUID,
    body: StepCreate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExpStepResponse:
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    step = await repo.add_step(exp_id, body.model_dump())
    return ExpStepResponse.model_validate(step)


@experiment_router.patch("/{exp_id}/steps/{step_id}/toggle", response_model=ExpStepResponse)
async def toggle_step(
    exp_id: uuid.UUID,
    step_id: uuid.UUID,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExpStepResponse:
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    step = await repo.get_step(exp_id, step_id)
    if step is None:
        raise ResourceNotFoundException("Etape introuvable.")

    step.completed = not step.completed
    if step.completed:
        step.completed_by = user.id
        step.completed_by_name = user.name
        step.completed_at = datetime.now(timezone.utc)
    else:
        step.completed_by = None
        step.completed_by_name = None
        step.completed_at = None

    await _publish_exp_event(exp_id, {
        "event": "step_toggled",
        "data": {
            "step_id": str(step.id),
            "completed": step.completed,
            "completed_by": user.name if step.completed else None,
        },
    })
    return ExpStepResponse.model_validate(step)


@experiment_router.delete("/{exp_id}/steps/{step_id}")
async def delete_step(
    exp_id: uuid.UUID,
    step_id: uuid.UUID,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
):
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    step = await repo.get_step(exp_id, step_id)
    if step is None:
        raise ResourceNotFoundException("Etape introuvable.")
    await repo.delete_step(step)
    return Response(status_code=204)


# === NOTES ===

@experiment_router.get("/{exp_id}/notes", response_model=list[ExpNoteResponse])
async def list_notes(
    exp_id: uuid.UUID,
    note_type: str | None = Query(None),
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> list[ExpNoteResponse]:
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    notes = await repo.list_notes(exp_id, note_type)
    return [ExpNoteResponse.model_validate(n) for n in notes]


@experiment_router.post("/{exp_id}/notes", status_code=status.HTTP_201_CREATED, response_model=ExpNoteResponse)
async def add_note(
    exp_id: uuid.UUID,
    body: NoteCreate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExpNoteResponse:
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    note = await repo.add_note(exp_id, {
        "text": body.text,
        "note_type": body.note_type,
        "author_id": user.id,
        "author_name": user.name,
    })

    await _publish_exp_event(exp_id, {
        "event": "note_added",
        "data": ExpNoteResponse.model_validate(note).model_dump(mode="json"),
    })
    return ExpNoteResponse.model_validate(note)


# === PHOTOS ===

@experiment_router.post("/{exp_id}/photos", status_code=status.HTTP_201_CREATED)
async def upload_experiment_photo(
    exp_id: uuid.UUID,
    file: UploadFile = File(...),
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> dict:
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)

    photo_allowed = {k: v for k, v in ALLOWED_EXTENSIONS.items() if k in PHOTO_EXTENSIONS}
    validate_file_upload(file, max_bytes=5 * 1024 * 1024, allowed=photo_allowed)

    minio = _minio()
    meta = await minio.upload(file, f"exp-photos/{exp_id}")
    presigned = await minio.get_presigned_url(meta["minio_key"])

    photos = list(exp.photos or [])
    photo_entry = {
        "minio_key": meta["minio_key"],
        "caption": "",
        "time": datetime.now(timezone.utc).isoformat(),
        "uid": str(user.id),
        "filename": meta["filename"],
        "size": meta["size"],
        "content_type": meta.get("content_type", "image/jpeg"),
        "url": presigned,
    }
    photos.append(photo_entry)
    await repo.update(exp, {"photos": photos})
    return photo_entry


@experiment_router.delete("/{exp_id}/photos/{idx}")
async def delete_experiment_photo(
    exp_id: uuid.UUID,
    idx: int,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
):
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    photos = list(exp.photos or [])
    if idx < 0 or idx >= len(photos):
        raise ResourceNotFoundException("Photo introuvable.")
    removed = photos.pop(idx)
    try:
        await _minio().delete(removed.get("minio_key", ""))
    except Exception:
        pass
    await repo.update(exp, {"photos": photos})
    return Response(status_code=204)


# === PRODUCTS / ANIMALS / FIGURES / COMMENTS ===

@experiment_router.put("/{exp_id}/products", response_model=ExperimentResponse)
async def update_products(
    exp_id: uuid.UUID, body: ProductsUpdate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentResponse:
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    await repo.update(exp, {"products_used": body.products})
    full = await repo.get_full(exp_id)
    return ExperimentResponse.model_validate(full)


@experiment_router.put("/{exp_id}/animals", response_model=ExperimentResponse)
async def update_animals_used(
    exp_id: uuid.UUID, body: AnimalsUpdate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentResponse:
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    await repo.update(exp, {"animals_used": body.animals})
    full = await repo.get_full(exp_id)
    return ExperimentResponse.model_validate(full)


@experiment_router.put("/{exp_id}/figures", response_model=ExperimentResponse)
async def update_figures(
    exp_id: uuid.UUID, body: FiguresUpdate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExperimentResponse:
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    await repo.update(exp, {"figures": body.figures})
    full = await repo.get_full(exp_id)
    return ExperimentResponse.model_validate(full)


@experiment_router.post("/{exp_id}/comments", status_code=status.HTTP_201_CREATED)
async def add_comment(
    exp_id: uuid.UUID,
    body: CommentCreate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
    db: AsyncSession = Depends(get_db),
) -> dict:
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    mentions = await _parse_and_resolve_mentions(db, user.team_id, body.text)

    comment = {
        "cid": str(uuid.uuid4()),
        "text": body.text,
        "author": user.name,
        "uid": str(user.id),
        "time": datetime.now(timezone.utc).isoformat(),
        "mentions": mentions,
        "read_by": [str(user.id)],
    }

    comments = list(exp.comments or [])
    comments.append(comment)
    await repo.update(exp, {"comments": comments})

    await _publish_exp_event(exp_id, {
        "event": "comment_added",
        "data": comment,
    })
    return comment


@experiment_router.delete("/{exp_id}/comments/{comment_uid}")
async def delete_comment(
    exp_id: uuid.UUID,
    comment_uid: str,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
):
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    comments = list(exp.comments or [])
    # Allow deletion by uid; only allow if own comment or any (team collaboration)
    comments = [c for c in comments if c.get("uid") != comment_uid]
    await repo.update(exp, {"comments": comments})
    return Response(status_code=204)


@experiment_router.post("/{exp_id}/comments/read-all", status_code=200)
async def mark_all_comments_read(
    exp_id: uuid.UUID,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Mark all comments in an experiment as read by the current user."""
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)
    uid = str(user.id)
    updated = False
    comments = list(exp.comments or [])
    for c in comments:
        if uid not in c.get("read_by", []):
            c.setdefault("read_by", []).append(uid)
            updated = True
    if updated:
        await repo.update(exp, {"comments": comments})
        await db.commit()
    return {"ok": True}


# === NOTE DELETE / UPDATE ===

@experiment_router.delete("/{exp_id}/notes/{note_id}")
async def delete_note(
    exp_id: uuid.UUID,
    note_id: uuid.UUID,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
):
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    note = await repo.get_note(exp_id, note_id)
    if note is None:
        raise ResourceNotFoundException("Note introuvable.")
    await repo.delete_note(note)
    return Response(status_code=204)


@experiment_router.patch("/{exp_id}/notes/{note_id}", response_model=ExpNoteResponse)
async def update_note(
    exp_id: uuid.UUID,
    note_id: uuid.UUID,
    body: NoteUpdate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExpNoteResponse:
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    note = await repo.get_note(exp_id, note_id)
    if note is None:
        raise ResourceNotFoundException("Note introuvable.")
    updates = body.model_dump(exclude_none=True)
    if not updates:
        return ExpNoteResponse.model_validate(note)
    await repo.update_note(note, updates)
    return ExpNoteResponse.model_validate(note)


# === STEP EDIT ===

@experiment_router.patch("/{exp_id}/steps/{step_id}", response_model=ExpStepResponse)
async def update_step(
    exp_id: uuid.UUID,
    step_id: uuid.UUID,
    body: StepCreate,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
) -> ExpStepResponse:
    await _get_experiment_for_team(exp_id, user.team_id, repo)
    step = await repo.get_step(exp_id, step_id)
    if step is None:
        raise ResourceNotFoundException("Etape introuvable.")
    step.description = body.description
    return ExpStepResponse.model_validate(step)


# ═══════════════════════════════════════════════════════════════════════════════
# OLA 2 — Export endpoints (PDF & Word scientific reports)
# These replace the previous stub GET /export/word.
# ═══════════════════════════════════════════════════════════════════════════════

import io as _io  # noqa: E402

from fastapi.responses import StreamingResponse  # noqa: E402

from app.schemas.export import ExportOptionsSchema  # noqa: E402
from app.services.export_service import (  # noqa: E402
    ExportOptions as _ExportOptions,
    ExportService,
)


def _get_export_service(db: AsyncSession) -> ExportService:
    """Build ExportService with optional MinIO integration."""
    try:
        minio_svc = _minio()
    except Exception:
        minio_svc = None
    return ExportService(db=db, minio_service=minio_svc)


@experiment_router.post("/{exp_id}/export/pdf")
async def export_pdf(
    exp_id: uuid.UUID,
    body: ExportOptionsSchema,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Generate a PDF scientific report for the experiment (OLA 2)."""
    from fastapi import HTTPException

    await _get_experiment_for_team(exp_id, user.team_id, repo)
    svc = _get_export_service(db)
    opts = _ExportOptions(**body.model_dump())

    try:
        pdf_bytes, filename = await svc.generate_pdf(exp_id, user.team_id, opts)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return StreamingResponse(
        _io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )


@experiment_router.post("/{exp_id}/export/word")
async def export_word(
    exp_id: uuid.UUID,
    body: ExportOptionsSchema,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Generate a Word (.docx) scientific report for the experiment (OLA 2)."""
    from fastapi import HTTPException

    await _get_experiment_for_team(exp_id, user.team_id, repo)
    svc = _get_export_service(db)
    opts = _ExportOptions(**body.model_dump())

    try:
        docx_bytes, filename = await svc.generate_word(exp_id, user.team_id, opts)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return StreamingResponse(
        _io.BytesIO(docx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(docx_bytes)),
        },
    )


# ═══════════════════════════════════════════════════════════════════════════════
# OLA 3 — Move experiment to project (drag & drop support)
# ═══════════════════════════════════════════════════════════════════════════════

from pydantic import BaseModel as _BaseModel  # noqa: E402


class MoveExperimentBody(_BaseModel):
    project_id: uuid.UUID | None = None


@experiment_router.patch("/{exp_id}/project")
async def move_experiment_to_project(
    exp_id: uuid.UUID,
    body: MoveExperimentBody,
    repo: ExperimentRepository = Depends(get_experiment_repo),
    user: User = Depends(get_team_member),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Move an experiment to a different project (or remove from any project)."""
    exp = await _get_experiment_for_team(exp_id, user.team_id, repo)

    if body.project_id:
        proj_repo = ProjectRepository(db)
        proj = await proj_repo.get_by_id(body.project_id)
        if proj and proj.team_id == user.team_id:
            exp.project_id = str(body.project_id)
            exp.project_name = proj.name
        else:
            exp.project_id = None
            exp.project_name = ""
    else:
        exp.project_id = None
        exp.project_name = ""

    await db.commit()
    return {"ok": True}
