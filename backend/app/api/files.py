"""
File endpoints — upload, download, delete.

Pattern: thin routes (Section 11.1) that validate HTTP concerns, then delegate
to MinIOService (storage) and FileRepository (database).
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import (
    AuthorizationException,
    ResourceNotFoundException,
)
from app.models.user import User
from app.repositories.file_repo import FileRepository, get_file_repo
from app.schemas.file import FileOut, FileRecordOut, PhotoOut
from app.services.minio_service import (
    ALLOWED_EXTENSIONS,
    PHOTO_EXTENSIONS,
    MinIOService,
    validate_file_upload,
)

# ── Routers ───────────────────────────────────────────────────────────────────

files_router = APIRouter(prefix="/api/files", tags=["files"])
photo_router = APIRouter(prefix="/api/experiments", tags=["experiment-photos"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _minio() -> MinIOService:
    """Return the application-wide MinIO singleton from app.state.

    Created once during lifespan startup (Section 11.6).
    """
    from app.main import app

    svc = getattr(app.state, "minio", None)
    if svc is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service de stockage indisponible.",
        )
    return svc  # type: ignore[return-value]


# ── POST /api/files/upload ────────────────────────────────────────────────────

@files_router.post("/upload", status_code=status.HTTP_201_CREATED, response_model=FileOut)
async def upload_file(
    file: UploadFile = File(...),
    exp_id: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileOut:
    """Upload a file to MinIO and record its metadata.

    If *exp_id* is supplied the file is placed under
    ``experiments/{exp_id}/`` and a row is inserted into ``exp_files``.

    Validates extension, MIME type and size (≤ 50 MB).
    """
    # Validate
    validate_file_upload(file)

    # Determine prefix and optional DB record
    if exp_id:
        prefix = f"experiments/{exp_id}"
    else:
        prefix = f"general/{current_user.team_id}"

    # Store in MinIO
    minio = _minio()
    meta = await minio.upload(file, prefix)
    presigned = minio.get_presigned_url(meta["minio_key"])

    # Persist DB record when linked to an experiment
    db_id: uuid.UUID | None = None
    if exp_id:
        repo = get_file_repo(db)
        record = await repo.create(
            {
                "exp_id": uuid.UUID(exp_id),
                "filename": meta["filename"],
                "minio_key": meta["minio_key"],
                "size_bytes": meta["size"],
                "content_type": meta["content_type"],
                "uploaded_by": current_user.id,
            }
        )
        db_id = record.id

    return FileOut(
        id=db_id,
        minio_key=meta["minio_key"],
        filename=meta["filename"],
        size=meta["size"],
        content_type=meta["content_type"],
        url=presigned,
    )


# ── GET /api/files/{file_id}/download ─────────────────────────────────────────

@files_router.get("/{file_id}/download")
async def download_file(
    file_id: uuid.UUID,
    repo: FileRepository = Depends(get_file_repo),
    current_user: User = Depends(get_current_user),
) -> RedirectResponse:
    """Redirect the caller to a time-limited (15 min) presigned download URL.

    Validates that the file record exists and the current user belongs to the
    experiment's team.
    """
    record = await repo.get_by_id(file_id)
    if record is None:
        raise ResourceNotFoundException("Fichier introuvable.")

    # Ownership check — only team members of the experiment's team may download
    # (imported inline to avoid top-level circular dependency)
    from sqlalchemy import select as _select
    from app.models.experiment import Experiment as _Experiment

    result = await repo.db.execute(
        _select(_Experiment).where(_Experiment.id == record.exp_id)
    )
    exp = result.scalar_one_or_none()
    if exp is None or str(exp.team_id) != str(current_user.team_id):
        raise AuthorizationException("Accès refusé.")

    url = _minio().get_presigned_url(record.minio_key)
    return RedirectResponse(url=url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


# ── GET /api/files/{file_id} ──────────────────────────────────────────────────

@files_router.get("/{file_id}", response_model=FileRecordOut)
async def get_file_info(
    file_id: uuid.UUID,
    repo: FileRepository = Depends(get_file_repo),
) -> FileRecordOut:
    """Return file metadata (including a presigned download URL)."""
    record = await repo.get_by_id(file_id)
    if record is None:
        raise ResourceNotFoundException("Fichier introuvable.")

    url = _minio().get_presigned_url(record.minio_key)
    return FileRecordOut(
        id=record.id,
        exp_id=record.exp_id,
        filename=record.filename,
        minio_key=record.minio_key,
        category=record.category,
        size_bytes=record.size_bytes,
        content_type=record.content_type,
        uploaded_by=record.uploaded_by,
        created_at=record.created_at,
        url=url,
    )


# ── DELETE /api/files/{file_id} ───────────────────────────────────────────────

@files_router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    file_id: uuid.UUID,
    repo: FileRepository = Depends(get_file_repo),
    current_user: User = Depends(get_current_user),
):
    """Delete a file from both MinIO and the database.

    Only the uploader or a team member of the experiment's team may delete.
    """
    record = await repo.get_by_id(file_id)
    if record is None:
        raise ResourceNotFoundException("Fichier introuvable.")

    # Ownership check
    from sqlalchemy import select as _select
    from app.models.experiment import Experiment as _Experiment

    result = await repo.db.execute(
        _select(_Experiment).where(_Experiment.id == record.exp_id)
    )
    exp = result.scalar_one_or_none()
    is_allowed = (
        str(record.uploaded_by) == str(current_user.id)
        if record.uploaded_by
        else False
    )
    if not is_allowed and (exp is None or str(exp.team_id) != str(current_user.team_id)):
        raise AuthorizationException("Accès refusé.")

    # Remove from MinIO first
    _minio().delete(record.minio_key)

    # Remove from database
    await repo.delete(file_id)


# ── POST /api/experiments/{exp_id}/photos ─────────────────────────────────────

@photo_router.post("/{exp_id}/photos", status_code=status.HTTP_201_CREATED, response_model=PhotoOut)
async def upload_photo(
    exp_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PhotoOut:
    """Upload a photo for an experiment.

    - Max 5 MB
    - JPEG / PNG / WebP only
    - Stored in ``exp-photos/{exp_id}/`` inside the MinIO bucket
    - Metadata returned for the caller to append to the experiment's JSONB
      ``photos`` array (Branch 6).
    """
    # Verify the experiment exists and belongs to the user's team
    from sqlalchemy import select as _select
    from app.models.experiment import Experiment as _Experiment

    result = await db.execute(
        _select(_Experiment).where(
            _Experiment.id == exp_id,
            _Experiment.team_id == current_user.team_id,
        )
    )
    if result.scalar_one_or_none() is None:
        raise ResourceNotFoundException("Expérience introuvable.")

    # Validate as photo (≤ 5 MB, image types only)
    photo_allowed = {k: v for k, v in ALLOWED_EXTENSIONS.items() if k in PHOTO_EXTENSIONS}
    validate_file_upload(file, max_bytes=5 * 1024 * 1024, allowed=photo_allowed)

    # Store in MinIO
    minio = _minio()
    meta = await minio.upload(file, f"exp-photos/{exp_id}")
    presigned = minio.get_presigned_url(meta["minio_key"])

    return PhotoOut(
        minio_key=meta["minio_key"],
        filename=meta["filename"],
        size=meta["size"],
        content_type=meta["content_type"],
        url=presigned,
    )
