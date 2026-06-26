"""
Pydantic v2 schemas for animals, matings, litters, and cohorts.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AnimalCreate(BaseModel):
    animal_id: str | None = Field(None, max_length=100)
    tmp_id: str | None = Field(None, max_length=100)
    species: str | None = Field("Souris", max_length=255)
    sex: str | None = Field(None, max_length=50)
    genotype: str | None = Field(None, max_length=500)
    lineage: str | None = Field(None, max_length=255)
    generation: str | None = Field(None, max_length=50)
    colony: str | None = Field(None, max_length=255)
    cage: str | None = Field(None, max_length=100)
    project: str | None = Field(None, max_length=255)
    birth_date: date | None = None
    dob_approx: bool = False
    father: str | None = Field(None, max_length=100)
    mother: str | None = Field(None, max_length=100)
    father_animal_id: uuid.UUID | None = None
    mother_animal_id: uuid.UUID | None = None
    litter_id: uuid.UUID | None = None
    status: str = "Vivant"
    tracking_status: str = "Disponible"
    usage: str | None = Field(None, max_length=255)
    entry_date: date | None = None
    notes: str | None = None


class AnimalUpdate(BaseModel):
    animal_id: str | None = Field(None, max_length=100)
    tmp_id: str | None = Field(None, max_length=100)
    species: str | None = Field(None, max_length=255)
    sex: str | None = Field(None, max_length=50)
    genotype: str | None = Field(None, max_length=500)
    lineage: str | None = Field(None, max_length=255)
    generation: str | None = Field(None, max_length=50)
    colony: str | None = Field(None, max_length=255)
    cage: str | None = Field(None, max_length=100)
    project: str | None = Field(None, max_length=255)
    birth_date: date | None = None
    dob_approx: bool | None = None
    father: str | None = Field(None, max_length=100)
    mother: str | None = Field(None, max_length=100)
    father_animal_id: uuid.UUID | None = None
    mother_animal_id: uuid.UUID | None = None
    litter_id: uuid.UUID | None = None
    status: str | None = None
    tracking_status: str | None = None
    usage: str | None = Field(None, max_length=255)
    entry_date: date | None = None
    notes: str | None = None


class AnimalNoteCreate(BaseModel):
    text: str = Field(..., min_length=1)
    level: str = Field("info")

    @field_validator("level")
    @classmethod
    def valid_level(cls, v: str) -> str:
        allowed = {"info", "warning", "critique"}
        if v not in allowed:
            raise ValueError(f"Level must be one of: {', '.join(sorted(allowed))}")
        return v


class ImportAnimal(BaseModel):
    animal_id: str | None = Field(None, max_length=100)
    tmp_id: str | None = Field(None, max_length=100)
    species: str | None = Field("Souris", max_length=255)
    sex: str | None = Field(None, max_length=50)
    genotype: str | None = Field(None, max_length=500)
    lineage: str | None = Field(None, max_length=255)
    generation: str | None = Field(None, max_length=50)
    colony: str | None = Field(None, max_length=255)
    cage: str | None = Field(None, max_length=100)
    project: str | None = Field(None, max_length=255)
    birth_date: date | None = None
    status: str = "Vivant"
    tracking_status: str = "Disponible"
    usage: str | None = None
    notes: str | None = None


class AnimalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    team_id: uuid.UUID
    animal_id: str | None = None
    tmp_id: str | None = None
    species: str | None = None
    sex: str | None = None
    genotype: str | None = None
    lineage: str | None = None
    generation: str | None = None
    colony: str | None = None
    cage: str | None = None
    project: str | None = None
    birth_date: date | None = None
    dob_approx: bool = False
    father: str | None = None
    mother: str | None = None
    father_animal_id: uuid.UUID | None = None
    mother_animal_id: uuid.UUID | None = None
    litter_id: uuid.UUID | None = None
    status: str
    tracking_status: str
    usage: str | None = None
    entry_date: date | None = None
    notes: str | None = None
    team_notes: list = []
    history: list = []
    date_unknown: bool = False
    genotype_status: str = "non_indique"
    created_by: uuid.UUID | None = None
    created_at: datetime


class AnimalListResponse(BaseModel):
    items: list[AnimalResponse]
    total: int
    page: int
    pages: int
    limit: int


class AnimalImportResult(BaseModel):
    imported: int
    errors: list[str] = Field(default_factory=list)


class AnimalStatsResponse(BaseModel):
    total: int = 0
    vivants: int = 0
    euthanasies: int = 0
    decedes: int = 0
    transferes: int = 0
    en_experience: int = 0
    a_sevrer: int = 0
    a_genotyper: int = 0
    notes_critiques_actives: int = 0
    active_matings: int = 0
    active_cohorts: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_tracking: dict[str, int] = Field(default_factory=dict)
    by_lineage: dict[str, int] = Field(default_factory=dict)
    by_usage: dict[str, int] = Field(default_factory=dict)
    by_species: dict[str, int] = Field(default_factory=dict)


class MatingCreate(BaseModel):
    male: str | None = Field(None, max_length=100)
    female: str | None = Field(None, max_length=100)
    male_animal_id: uuid.UUID | None = None
    female_animal_id: uuid.UUID | None = None
    cage: str | None = Field(None, max_length=100)
    start_date: date | None = None
    notes: str | None = None


class MatingUpdate(BaseModel):
    male: str | None = Field(None, max_length=100)
    female: str | None = Field(None, max_length=100)
    male_animal_id: uuid.UUID | None = None
    female_animal_id: uuid.UUID | None = None
    cage: str | None = Field(None, max_length=100)
    start_date: date | None = None
    status: str | None = None
    notes: str | None = None


class MatingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    team_id: uuid.UUID
    male: str | None = None
    female: str | None = None
    male_animal_id: uuid.UUID | None = None
    female_animal_id: uuid.UUID | None = None
    cage: str | None = None
    start_date: date | None = None
    status: str = "active"
    notes: str | None = None
    created_by: uuid.UUID | None = None
    created_at: datetime


class MatingListResponse(BaseModel):
    items: list[MatingResponse]
    total: int
    page: int
    pages: int
    limit: int


class LitterCreate(BaseModel):
    mating_id: uuid.UUID | None = None
    number: int | None = None
    dob: date | None = None
    dob_approx: bool = False
    count: int = Field(0, ge=0)
    cage: str | None = Field(None, max_length=100)
    species: str | None = Field(None, max_length=255)
    lineage: str | None = Field(None, max_length=255)
    colony: str | None = Field(None, max_length=255)
    generation: str | None = Field(None, max_length=50)
    notes: str | None = None


class LitterUpdate(BaseModel):
    mating_id: uuid.UUID | None = None
    number: int | None = None
    dob: date | None = None
    dob_approx: bool | None = None
    count: int | None = Field(None, ge=0)
    cage: str | None = Field(None, max_length=100)
    species: str | None = Field(None, max_length=255)
    lineage: str | None = Field(None, max_length=255)
    colony: str | None = Field(None, max_length=255)
    generation: str | None = Field(None, max_length=50)
    notes: str | None = None


class LitterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    team_id: uuid.UUID
    mating_id: uuid.UUID | None = None
    number: int | None = None
    dob: date | None = None
    dob_approx: bool = False
    count: int = 0
    cage: str | None = None
    species: str | None = None
    lineage: str | None = None
    colony: str | None = None
    generation: str | None = None
    notes: str | None = None
    created_by: uuid.UUID | None = None
    created_at: datetime


class LitterDetailResponse(LitterResponse):
    animals: list[AnimalResponse] = []


class LitterListResponse(BaseModel):
    items: list[LitterResponse]
    total: int
    page: int
    pages: int
    limit: int


class CohortCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    project: str | None = Field(None, max_length=255)
    type: str | None = Field(None, max_length=100)
    goal: str | None = None
    sex_criteria: str | None = Field(None, max_length=100)
    geno_criteria: str | None = Field(None, max_length=500)
    status: str = "actif"

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Le nom ne peut pas etre vide.")
        return stripped


class CohortUpdate(BaseModel):
    name: str | None = Field(None, max_length=255)
    project: str | None = Field(None, max_length=255)
    type: str | None = Field(None, max_length=100)
    goal: str | None = None
    sex_criteria: str | None = Field(None, max_length=100)
    geno_criteria: str | None = Field(None, max_length=500)
    status: str | None = None


class CohortAddAnimalsRequest(BaseModel):
    animal_ids: list[uuid.UUID] = Field(..., min_length=1)


class CohortResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    project: str | None = None
    type: str | None = None
    goal: str | None = None
    sex_criteria: str | None = None
    geno_criteria: str | None = None
    status: str = "actif"
    created_by: uuid.UUID | None = None
    created_at: datetime


class CohortDetailResponse(CohortResponse):
    animals: list[AnimalResponse] = []
    animal_count: int = 0


class CohortListResponse(BaseModel):
    items: list[CohortResponse]
    total: int
    page: int
    pages: int
    limit: int


# ── Animal Comments ────────────────────────────────────────────────────────────

class AnimalCommentCreate(BaseModel):
    text: str
    mentions: list[str] = []


class AnimalCommentOut(BaseModel):
    id: uuid.UUID
    animal_id: uuid.UUID
    text: str
    created_by: uuid.UUID | None
    created_at: datetime
    read_by: list[str]
    mentions: list[str] = []

    model_config = ConfigDict(from_attributes=True)
