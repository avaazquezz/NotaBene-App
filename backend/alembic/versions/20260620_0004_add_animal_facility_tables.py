"""add animal facility tables: matings, litters, cohorts, cohort_animals

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-20 15:30:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── matings ───────────────────────────────────────────────────────────────
    op.create_table(
        "matings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("team_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("male", sa.String(100), nullable=True),
        sa.Column("female", sa.String(100), nullable=True),
        sa.Column("male_animal_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("animals.id", ondelete="SET NULL"), nullable=True),
        sa.Column("female_animal_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("animals.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cage", sa.String(100), nullable=True),
        sa.Column("start_date", sa.Date, nullable=True),
        sa.Column("status", sa.String(50), nullable=False,
                  server_default=sa.text("'active'")),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
    )

    # ── litters ───────────────────────────────────────────────────────────────
    op.create_table(
        "litters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("team_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mating_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("matings.id", ondelete="SET NULL"), nullable=True),
        sa.Column("number", sa.Integer, nullable=True),
        sa.Column("dob", sa.Date, nullable=True),
        sa.Column("dob_approx", sa.Boolean, nullable=False,
                  server_default=sa.text("false")),
        sa.Column("count", sa.Integer, nullable=False,
                  server_default=sa.text("0")),
        sa.Column("cage", sa.String(100), nullable=True),
        sa.Column("species", sa.String(255), nullable=True),
        sa.Column("lineage", sa.String(255), nullable=True),
        sa.Column("colony", sa.String(255), nullable=True),
        sa.Column("generation", sa.String(50), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
    )

    # ── cohorts ───────────────────────────────────────────────────────────────
    op.create_table(
        "cohorts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("team_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("project", sa.String(255), nullable=True),
        sa.Column("type", sa.String(100), nullable=True),
        sa.Column("goal", sa.Text, nullable=True),
        sa.Column("sex_criteria", sa.String(100), nullable=True),
        sa.Column("geno_criteria", sa.String(500), nullable=True),
        sa.Column("status", sa.String(50), nullable=False,
                  server_default=sa.text("'actif'")),
        sa.Column("created_by", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
    )

    # ── cohort_animals (join table) ───────────────────────────────────────────
    op.create_table(
        "cohort_animals",
        sa.Column("cohort_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("cohorts.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("animals.id", ondelete="CASCADE"),
                  primary_key=True),
    )


def downgrade() -> None:
    op.drop_table("cohort_animals")
    op.drop_table("cohorts")
    op.drop_table("litters")
    op.drop_table("matings")
