from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, ForeignKey, String, Text, func, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String as SAString

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.exp_file import ExpFile
    from app.models.exp_note import ExpNote
    from app.models.exp_step import ExpStep


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    readout: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    protocol_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default="En cours", server_default="En cours"
    )
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(SAString), server_default=text("'{}'"), nullable=False
    )
    antibodies: Mapped[list] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb"), nullable=False
    )
    project_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    products_used: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    animals_used: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    photos: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    figures: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    comments: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    history: Mapped[list] = mapped_column(
        JSONB, default=list, nullable=False
    )
    linked_protocol_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    linked_protocol_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # OLA-1 Tarea 3: immutable snapshot of the protocol at time of linking
    protocol_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # ── Relationships (for selectinload) ──────────────────────────────────
    steps: Mapped[List["ExpStep"]] = relationship(
        "ExpStep", back_populates="experiment",
        cascade="all, delete-orphan", lazy="raise",
        order_by="ExpStep.step_order"
    )
    notes: Mapped[List["ExpNote"]] = relationship(
        "ExpNote", back_populates="experiment",
        cascade="all, delete-orphan", lazy="raise",
        order_by="ExpNote.created_at.desc()"
    )
    files: Mapped[List["ExpFile"]] = relationship(
        "ExpFile", back_populates="experiment",
        cascade="all, delete-orphan", lazy="raise",
        order_by="ExpFile.created_at.desc()"
    )
