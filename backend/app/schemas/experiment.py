"""
Experiment schemas — Pydantic v2 models.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ExpStepResponse(BaseModel):
    id: uuid.UUID
    exp_id: uuid.UUID
    step_order: int
    description: str
    completed: bool = False
    completed_by: uuid.UUID | None = None
    completed_by_name: str | None = None
    completed_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class ExpNoteResponse(BaseModel):
    id: uuid.UUID
    exp_id: uuid.UUID
    author_id: uuid.UUID | None = None
    author_name: str
    text: str
    note_type: str = "observation"
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ExpFileResponse(BaseModel):
    id: uuid.UUID
    exp_id: uuid.UUID
    filename: str
    minio_key: str
    category: str = "Autre"
    size_bytes: int | None = None
    content_type: str | None = None
    uploaded_by: uuid.UUID | None = None
    created_at: datetime
    url: str = ""
    model_config = ConfigDict(from_attributes=True)


class AntibodyOut(BaseModel):
    type: str = "Primaire"
    name: str = ""
    supplier: str = ""
    species: str = ""
    dilution: str = ""
    channel: str = ""
    conditions: str = ""


class ProductOut(BaseModel):
    id: str | None = None
    name: str = ""
    reference: str = ""
    lot: str = ""
    supplier: str = ""
    qty: str = ""
    unit: str = ""
    dilution: str = ""
    channel: str = ""
    conditions: str = ""
    date_expiry: str | None = None


class AnimalUsedOut(BaseModel):
    id: str | None = None
    animal_id: str | None = None
    role: str = ""
    use_date: str = ""
    note: str = ""
    sex: str | None = None
    genotype: str | None = None
    colony: str | None = None
    cage: str | None = None


class PhotoOut(BaseModel):
    minio_key: str
    caption: str = ""
    time: str = ""
    uid: str = ""


class FigureImageOut(BaseModel):
    minio_key: str
    label: str = ""


class FigureOut(BaseModel):
    title: str = ""
    legend: str = ""
    layout: str = "1x1"
    images: list[FigureImageOut] = Field(default_factory=list)


class CommentOut(BaseModel):
    text: str
    author: str
    uid: str
    time: str
    mentions: list[str] = Field(default_factory=list)


class HistoryEntryOut(BaseModel):
    event: str
    date: str
    author: str
    comment: str | None = None


class ExperimentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    project_id: uuid.UUID | None = None
    project_name: str | None = None
    type: str | None = None
    goal: str | None = None
    readout: str | None = None
    description: str | None = None
    protocol_text: str | None = None
    status: str = "Planifiée"
    tags: list[str] = Field(default_factory=list)
    antibodies: list[dict] = Field(default_factory=list)
    steps: list[dict] = Field(default_factory=list)
    linked_protocol_id: uuid.UUID | None = None


class ExperimentUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=500)
    project_id: uuid.UUID | None = None
    project_name: str | None = None
    type: str | None = None
    goal: str | None = None
    readout: str | None = None
    description: str | None = None
    protocol_text: str | None = None
    tags: list[str] | None = None
    antibodies: list[dict] | None = None
    products_used: list[dict] | None = None
    animals_used: list[dict] | None = None
    figures: list[dict] | None = None


class StatusChangeRequest(BaseModel):
    status: str = Field(..., min_length=1, max_length=50)


class NoteCreate(BaseModel):
    text: str = Field(..., min_length=1)
    note_type: str = "observation"


class NoteUpdate(BaseModel):
    text: str | None = Field(None, min_length=1, max_length=10000)
    note_type: str | None = None


class StepCreate(BaseModel):
    description: str = Field(..., min_length=1)
    step_order: int | None = None


class CommentCreate(BaseModel):
    text: str = Field(..., min_length=1)


class ProductsUpdate(BaseModel):
    products: list[dict] = Field(default_factory=list)


class AnimalsUpdate(BaseModel):
    animals: list[dict] = Field(default_factory=list)


class FiguresUpdate(BaseModel):
    figures: list[dict] = Field(default_factory=list)


class FileCategoryUpdate(BaseModel):
    category: str


class ExperimentListResponse(BaseModel):
    items: list["ExperimentResponse"] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    pages: int = 1
    limit: int = 20


class ExperimentResponse(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    project_id: uuid.UUID | None = None
    project_name: str | None = None
    title: str
    type: str | None = None
    goal: str | None = None
    readout: str | None = None
    description: str | None = None
    protocol_text: str | None = None
    status: str
    tags: list[str] = Field(default_factory=list)
    antibodies: list[dict] = Field(default_factory=list)
    products_used: list[dict] = Field(default_factory=list)
    animals_used: list[dict] = Field(default_factory=list)
    photos: list[dict] = Field(default_factory=list)
    figures: list[dict] = Field(default_factory=list)
    comments: list[dict] = Field(default_factory=list)
    history: list[dict] = Field(default_factory=list)
    linked_protocol_id: uuid.UUID | None = None
    linked_protocol_name: str | None = None
    protocol_snapshot: dict | None = None
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime
    steps: list[ExpStepResponse] = Field(default_factory=list)
    notes: list[ExpNoteResponse] = Field(default_factory=list)
    files: list[ExpFileResponse] = Field(default_factory=list)
    model_config = ConfigDict(from_attributes=True)


ExperimentListResponse.model_rebuild()
