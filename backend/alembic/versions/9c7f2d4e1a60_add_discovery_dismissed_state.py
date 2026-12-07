"""Add dismissal state to discoveries.

Revision ID: 9c7f2d4e1a60
Revises: 4d2a9c7b1e60
Create Date: 2026-10-17
"""

from alembic import op
import sqlalchemy as sa

revision = "9c7f2d4e1a60"
down_revision = "4d2a9c7b1e60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "discoveries",
        sa.Column("is_dismissed", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("discoveries", "is_dismissed")
