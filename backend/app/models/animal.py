from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Animal(Base):
    __tablename__ = "animals"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
    )
    animal_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    species: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sex: Mapped[str | None] = mapped_column(String(50), nullable=True)
    genotype: Mapped[str | None] = mapped_column(String(500), nullable=True)
    cage: Mapped[str | None] = mapped_column(String(100), nullable=True)
    colony: Mapped[str | None] = mapped_column(String(255), nullable=True)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    entry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default="Vivant", server_default="Vivant"
    )
    usage: Mapped[str | None] = mapped_column(String(255), nullable=True)
    exp_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiments.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tmp_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lineage: Mapped[str | None] = mapped_column(String(255), nullable=True)
    generation: Mapped[str | None] = mapped_column(String(50), nullable=True)
    father: Mapped[str | None] = mapped_column(String(100), nullable=True)
    mother: Mapped[str | None] = mapped_column(String(100), nullable=True)
    father_animal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="SET NULL"),
        nullable=True,
    )
    mother_animal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="SET NULL"),
        nullable=True,
    )
    litter_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    dob_approx: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    tracking_status: Mapped[str] = mapped_column(
        String(100), default="Disponible", nullable=False
    )
    project: Mapped[str | None] = mapped_column(String(255), nullable=True)
    team_notes: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    history: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    date_unknown: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    genotype_status: Mapped[str] = mapped_column(String(50), default="non_indique", nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
