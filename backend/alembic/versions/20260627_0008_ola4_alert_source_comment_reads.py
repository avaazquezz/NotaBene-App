"""OLA-4: add source_type and inventory_item_id to alerts

Revision ID: 0008
Revises: 0007
Create Date: 2026-06-27
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0008"
down_revision: Union[str, None] = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('alerts', sa.Column('source_type', sa.String(50), nullable=True))
    op.add_column('alerts', sa.Column(
        'inventory_item_id',
        postgresql.UUID(as_uuid=True),
        sa.ForeignKey('inventory.id', ondelete='SET NULL'),
        nullable=True,
    ))


def downgrade() -> None:
    op.drop_column('alerts', 'inventory_item_id')
    op.drop_column('alerts', 'source_type')
