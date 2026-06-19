"""add is_admin is_active to users and jti to refresh_tokens

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-19 14:15:00.000000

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
    # ── Add is_admin to users ─────────────────────────────────────────────────
    op.add_column(
        "users",
        sa.Column(
            "is_admin",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    # ── Add is_active to users ────────────────────────────────────────────────
    op.add_column(
        "users",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )

    # ── Add jti to refresh_tokens ─────────────────────────────────────────────
    # jti is unique per JWT token. For existing rows, generate a random UUID
    # via gen_random_uuid() so the NOT NULL + UNIQUE constraints are satisfied.
    op.add_column(
        "refresh_tokens",
        sa.Column(
            "jti",
            sa.String(64),
            nullable=False,
            server_default=sa.text("gen_random_uuid()::text"),
        ),
    )
    op.create_unique_constraint("uq_refresh_tokens_jti", "refresh_tokens", ["jti"])


def downgrade() -> None:
    op.drop_constraint("uq_refresh_tokens_jti", "refresh_tokens", type_="unique")
    op.drop_column("refresh_tokens", "jti")
    op.drop_column("users", "is_active")
    op.drop_column("users", "is_admin")
