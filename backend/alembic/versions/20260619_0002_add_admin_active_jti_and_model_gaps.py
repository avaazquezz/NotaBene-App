"""add is_admin/is_active to users, jti to refresh_tokens, and fill model gaps

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-19 14:30:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── users: is_admin, is_active ────────────────────────────────────────────
    op.add_column("users",
        sa.Column("is_admin", sa.Boolean(), nullable=False,
                  server_default=sa.text("false")))
    op.add_column("users",
        sa.Column("is_active", sa.Boolean(), nullable=False,
                  server_default=sa.text("true")))

    # ── refresh_tokens: jti ───────────────────────────────────────────────────
    op.add_column("refresh_tokens",
        sa.Column("jti", sa.String(64), nullable=False,
                  server_default=sa.text("gen_random_uuid()::text")))
    op.create_unique_constraint("uq_refresh_tokens_jti", "refresh_tokens", ["jti"])

    # ── teams: access_grants, plan, is_active, last_activity_at ───────────────
    op.add_column("teams",
        sa.Column("access_grants", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'{}'::jsonb")))
    op.add_column("teams",
        sa.Column("plan", sa.String(50), nullable=False,
                  server_default=sa.text("'free'")))
    op.add_column("teams",
        sa.Column("is_active", sa.Boolean(), nullable=False,
                  server_default=sa.text("true")))
    op.add_column("teams",
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True))

    # ── projects: status, tags, updated_at ────────────────────────────────────
    op.add_column("projects",
        sa.Column("status", sa.String(50), nullable=False,
                  server_default=sa.text("'Actif'")))
    op.add_column("projects",
        sa.Column("tags", postgresql.ARRAY(sa.Text), nullable=False,
                  server_default=sa.text("'{}'")))
    op.add_column("projects",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))

    # ── experiments: project_name, products_used, animals_used, photos, ───────
    #                  figures, comments, history                                
    op.add_column("experiments",
        sa.Column("project_name", sa.String(255), nullable=True))
    op.add_column("experiments",
        sa.Column("products_used", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))
    op.add_column("experiments",
        sa.Column("animals_used", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))
    op.add_column("experiments",
        sa.Column("photos", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))
    op.add_column("experiments",
        sa.Column("figures", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))
    op.add_column("experiments",
        sa.Column("comments", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))
    op.add_column("experiments",
        sa.Column("history", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))

    # ── animals: make animal_id nullable, then add many new columns ───────────
    op.alter_column("animals", "animal_id",
                    existing_type=sa.String(100), nullable=True)
    op.add_column("animals",
        sa.Column("tmp_id", sa.String(100), nullable=True))
    op.add_column("animals",
        sa.Column("lineage", sa.String(255), nullable=True))
    op.add_column("animals",
        sa.Column("generation", sa.String(50), nullable=True))
    op.add_column("animals",
        sa.Column("father", sa.String(100), nullable=True))
    op.add_column("animals",
        sa.Column("mother", sa.String(100), nullable=True))
    op.add_column("animals",
        sa.Column("father_animal_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("animals",
        sa.Column("mother_animal_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("animals",
        sa.Column("litter_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("animals",
        sa.Column("dob_approx", sa.Boolean(), nullable=False,
                  server_default=sa.text("false")))
    op.add_column("animals",
        sa.Column("tracking_status", sa.String(100), nullable=False,
                  server_default=sa.text("'Disponible'")))
    op.add_column("animals",
        sa.Column("project", sa.String(255), nullable=True))
    op.add_column("animals",
        sa.Column("team_notes", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))
    op.add_column("animals",
        sa.Column("history", postgresql.JSONB, nullable=False,
                  server_default=sa.text("'[]'::jsonb")))
    # Self-referencing FKs for father/mother
    op.create_foreign_key("fk_animals_father", "animals", "animals",
                          ["father_animal_id"], ["id"], ondelete="SET NULL")
    op.create_foreign_key("fk_animals_mother", "animals", "animals",
                          ["mother_animal_id"], ["id"], ondelete="SET NULL")

    # ── alerts: type, alert_key, mentions ─────────────────────────────────────
    op.add_column("alerts",
        sa.Column("type", sa.String(50), nullable=False,
                  server_default=sa.text("'manual'")))
    op.add_column("alerts",
        sa.Column("alert_key", sa.String(255), nullable=True))
    op.add_column("alerts",
        sa.Column("mentions", postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
                  nullable=False, server_default=sa.text("'{}'")))


def downgrade() -> None:
    # ── alerts ────────────────────────────────────────────────────────────────
    op.drop_column("alerts", "mentions")
    op.drop_column("alerts", "alert_key")
    op.drop_column("alerts", "type")

    # ── animals ───────────────────────────────────────────────────────────────
    op.drop_constraint("fk_animals_mother", "animals", type_="foreignkey")
    op.drop_constraint("fk_animals_father", "animals", type_="foreignkey")
    op.drop_column("animals", "history")
    op.drop_column("animals", "team_notes")
    op.drop_column("animals", "project")
    op.drop_column("animals", "tracking_status")
    op.drop_column("animals", "dob_approx")
    op.drop_column("animals", "litter_id")
    op.drop_column("animals", "mother_animal_id")
    op.drop_column("animals", "father_animal_id")
    op.drop_column("animals", "mother")
    op.drop_column("animals", "father")
    op.drop_column("animals", "generation")
    op.drop_column("animals", "lineage")
    op.drop_column("animals", "tmp_id")
    op.alter_column("animals", "animal_id",
                    existing_type=sa.String(100), nullable=False)

    # ── experiments ───────────────────────────────────────────────────────────
    op.drop_column("experiments", "history")
    op.drop_column("experiments", "comments")
    op.drop_column("experiments", "figures")
    op.drop_column("experiments", "photos")
    op.drop_column("experiments", "animals_used")
    op.drop_column("experiments", "products_used")
    op.drop_column("experiments", "project_name")

    # ── projects ──────────────────────────────────────────────────────────────
    op.drop_column("projects", "updated_at")
    op.drop_column("projects", "tags")
    op.drop_column("projects", "status")

    # ── teams ─────────────────────────────────────────────────────────────────
    op.drop_column("teams", "last_activity_at")
    op.drop_column("teams", "is_active")
    op.drop_column("teams", "plan")
    op.drop_column("teams", "access_grants")

    # ── refresh_tokens ────────────────────────────────────────────────────────
    op.drop_constraint("uq_refresh_tokens_jti", "refresh_tokens", type_="unique")
    op.drop_column("refresh_tokens", "jti")

    # ── users ─────────────────────────────────────────────────────────────────
    op.drop_column("users", "is_active")
    op.drop_column("users", "is_admin")
