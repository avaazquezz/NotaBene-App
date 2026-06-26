"""OLA-1: add protocol extra fields and protocol_snapshot to experiments

Revision ID: 0006
Revises: 0005
Create Date: 2026-06-26
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── protocols: new fields ─────────────────────────────────────────────────
    op.add_column(
        "protocols",
        sa.Column(
            "recommended_reagents",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "protocols",
        sa.Column(
            "recommended_antibodies",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "protocols",
        sa.Column("experimental_conditions", sa.Text(), nullable=True),
    )
    op.add_column(
        "protocols",
        sa.Column(
            "linked_files",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )

    # ── experiments: protocol_snapshot ────────────────────────────────────────
    op.add_column(
        "experiments",
        sa.Column(
            "protocol_snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("experiments", "protocol_snapshot")
    op.drop_column("protocols", "linked_files")
    op.drop_column("protocols", "experimental_conditions")
    op.drop_column("protocols", "recommended_antibodies")
    op.drop_column("protocols", "recommended_reagents")
