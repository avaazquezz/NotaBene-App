"""add completed_by_name to exp_steps

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-22
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "exp_steps",
        sa.Column("completed_by_name", sa.String(255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("exp_steps", "completed_by_name")
