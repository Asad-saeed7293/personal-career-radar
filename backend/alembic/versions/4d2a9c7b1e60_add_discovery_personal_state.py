"""Add persisted bookmark and read state to discoveries.

Revision ID: 4d2a9c7b1e60
Revises: 8b9f3e1a6c4d
Create Date: 2026-10-17
"""

from alembic import op
import sqlalchemy as sa

revision = "4d2a9c7b1e60"
down_revision = "8b9f3e1a6c4d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_discoveries_first_seen_at", "discoveries", ["first_seen_at"])
    op.add_column(
        "discoveries",
        sa.Column("is_bookmarked", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "discoveries",
        sa.Column("is_read", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("discoveries", "is_read")
    op.drop_column("discoveries", "is_bookmarked")
    op.drop_index("ix_discoveries_first_seen_at", table_name="discoveries")
