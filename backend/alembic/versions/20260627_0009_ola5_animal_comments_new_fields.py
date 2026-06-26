"""Ola 5: animal_comments table + date_unknown/genotype_status fields on animals"""

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID


def upgrade() -> None:
    # 1. Crear tabla animal_comments
    op.create_table(
        "animal_comments",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("animal_id", UUID(as_uuid=True), sa.ForeignKey("animals.id", ondelete="CASCADE"), nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("read_by", JSONB, server_default=sa.text("'[]'::jsonb"), nullable=False),
    )
    op.create_index("ix_animal_comments_animal_id", "animal_comments", ["animal_id"])

    # 2. Añadir columnas a animals
    op.add_column("animals", sa.Column("date_unknown", sa.Boolean, server_default=sa.text("false"), nullable=False))
    op.add_column("animals", sa.Column("genotype_status", sa.String(50), server_default="non_indique", nullable=False))


def downgrade() -> None:
    # Invertir en orden contrario
    op.drop_column("animals", "genotype_status")
    op.drop_column("animals", "date_unknown")
    op.drop_index("ix_animal_comments_animal_id", table_name="animal_comments")
    op.drop_table("animal_comments")
