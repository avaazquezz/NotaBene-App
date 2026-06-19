"""
Pydantic schemas for file endpoints.

Separated into Input (validation) and Output (serialisation) as per Section 11.7.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


# ── Output ────────────────────────────────────────────────────────────────────

class FileOut(BaseModel):
    """Returned by POST /api/files/upload and GET lookups."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID | None = None
    minio_key: str
    filename: str
    size: int
    content_type: str | None = None
    url: str | None = None


class FileRecordOut(BaseModel):
    """Complete exp_file DB record (used for GET /api/files/{id}/download)."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    exp_id: uuid.UUID
    filename: str
    minio_key: str
    category: str
    size_bytes: int | None = None
    content_type: str | None = None
    uploaded_by: uuid.UUID | None = None
    created_at: datetime
    url: str | None = None


class PhotoOut(BaseModel):
    """Returned by POST /api/experiments/{id}/photos."""
    minio_key: str
    filename: str
    size: int
    content_type: str | None = None
    url: str | None = None
