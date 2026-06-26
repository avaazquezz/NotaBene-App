"""
Pydantic v2 schemas for Protocols.

Input schemas validate user-supplied data strictly.
Output schemas serialise ORM objects for API responses.
Follows DEVELOPMENT_GUIDE.md Section 11.7 — always split Input / Output.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, computed_field


# ══════════════════════════════════════════════════════════════════════════════
# Shared validators
# ══════════════════════════════════════════════════════════════════════════════

ALLOWED_CATEGORIES = {
    "Western Blot", "ELISA", "PCR", "qPCR", "RT-PCR",
    "Immunofluorescence", "IHC", "FACS / Flow cytometry",
    "Immunoprécipitation", "Microscopie", "Culture cellulaire",
    "Procédure animale", "Chirurgie", "Génotypage",
    "Extraction ADN/ARN", "Séquençage", "Clonage", "CRISPR",
    "Autre",
}


# ══════════════════════════════════════════════════════════════════════════════
# Protocol — Input
# ══════════════════════════════════════════════════════════════════════════════

class ProtocolCreate(BaseModel):
    """Body for POST /api/protocols."""

    name: str = Field(..., min_length=1, max_length=500)
    category: str | None = Field(None, max_length=255)
    description: str | None = None
    steps: str | None = None
    tags: list[str] = Field(default_factory=list)
    reagents: str | None = None
    conditions: str | None = None
    # OLA-1 new fields
    recommended_reagents: list[str] = Field(default_factory=list)
    recommended_antibodies: list[str] = Field(default_factory=list)
    experimental_conditions: str | None = None
    linked_files: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Le nom du protocole ne peut pas être vide.")
        return stripped

    @field_validator("tags")
    @classmethod
    def normalise_tags(cls, v: list[str]) -> list[str]:
        return [t.strip().lower() for t in v if t.strip()][:20]  # max 20 tags

    @field_validator("category")
    @classmethod
    def strip_category(cls, v: str | None) -> str | None:
        return v.strip() if v else None


class ProtocolUpdate(BaseModel):
    """Body for PATCH /api/protocols/{id}."""

    name: str | None = Field(None, min_length=1, max_length=500)
    category: str | None = Field(None, max_length=255)
    description: str | None = None
    steps: str | None = None
    tags: list[str] | None = None
    reagents: str | None = None
    conditions: str | None = None
    # OLA-1 new fields
    recommended_reagents: list[str] | None = None
    recommended_antibodies: list[str] | None = None
    experimental_conditions: str | None = None
    linked_files: list[str] | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str | None) -> str | None:
        if v is not None:
            stripped = v.strip()
            if not stripped:
                raise ValueError("Le nom du protocole ne peut pas être vide.")
            return stripped
        return v

    @field_validator("tags")
    @classmethod
    def normalise_tags(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return [t.strip().lower() for t in v if t.strip()][:20]


class ProtocolLinkRequest(BaseModel):
    """Body for POST /api/protocols/{id}/link — link a protocol to an experiment."""
    experiment_id: uuid.UUID


class ProtocolImportItem(BaseModel):
    """Single protocol row from a bulk import."""
    name: str = Field(..., min_length=1, max_length=500)
    category: str | None = Field(None, max_length=255)
    description: str | None = None
    steps: str | None = None
    tags: list[str] = Field(default_factory=list)
    reagents: str | None = None
    conditions: str | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Protocol — Output
# ══════════════════════════════════════════════════════════════════════════════

class ProtocolOut(BaseModel):
    """Full protocol response — used for GET single and POST/PATCH responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    category: str | None
    description: str | None
    steps: str | None
    tags: list[str]
    reagents: str | None
    conditions: str | None
    archived: bool
    usage_count: int
    # OLA-1 new fields
    recommended_reagents: list[str] = Field(default_factory=list)
    recommended_antibodies: list[str] = Field(default_factory=list)
    experimental_conditions: str | None = None
    linked_files: list[str] = Field(default_factory=list)
    created_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def step_count(self) -> int:
        """Count non-empty lines in steps text as a convenience field."""
        if not self.steps:
            return 0
        return sum(1 for line in self.steps.splitlines() if line.strip())

    @computed_field
    @property
    def has_reagents(self) -> bool:
        return bool(self.reagents and self.reagents.strip())


class ProtocolSummary(BaseModel):
    """Lightweight protocol — used in paginated list view."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    category: str | None
    description: str | None
    tags: list[str]
    archived: bool
    usage_count: int
    created_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def step_count(self) -> int:
        return 0  # Not loaded in list — steps are heavy text fields


class ProtocolPaginated(BaseModel):
    """Paginated list response for protocols."""

    items: list[ProtocolSummary]
    total: int
    page: int
    pages: int
    limit: int


class ProtocolImportResult(BaseModel):
    """Result of a bulk import operation."""
    imported: int
    skipped: int
    errors: list[str]
