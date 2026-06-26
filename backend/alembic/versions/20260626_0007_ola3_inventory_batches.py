"""OLA-3: add inventory_batches table (módulos 8B, 8C, 8D)

Revision ID: 0007
Revises: 0006
Create Date: 2026-06-26
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "inventory_batches",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "inventory_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("inventory.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("lot_number", sa.String(255), nullable=True),
        sa.Column("batch_number", sa.String(255), nullable=True),
        sa.Column(
            "quantity",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("date_reception", sa.Date(), nullable=True),
        sa.Column("date_ouverture", sa.Date(), nullable=True),
        sa.Column("date_expiry", sa.Date(), nullable=True),
        sa.Column("conditions", sa.String(255), nullable=True),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column(
            "status",
            sa.String(50),
            nullable=False,
            server_default="Neuf",
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_inventory_batches_inventory_id",
        "inventory_batches",
        ["inventory_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_inventory_batches_inventory_id", table_name="inventory_batches")
    op.drop_table("inventory_batches")
