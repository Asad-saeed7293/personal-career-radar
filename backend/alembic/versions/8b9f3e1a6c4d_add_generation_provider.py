"""record content provenance for briefings and missions

Revision ID: 8b9f3e1a6c4d
Revises: ef4dcad715fa
Create Date: 2026-10-16
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8b9f3e1a6c4d"
down_revision: Union[str, Sequence[str], None] = "ef4dcad715fa"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "briefings",
        sa.Column("generation_provider", sa.String(length=32), server_default="unknown", nullable=False),
    )
    op.add_column(
        "missions",
        sa.Column("generation_provider", sa.String(length=32), server_default="unknown", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("missions", "generation_provider")
    op.drop_column("briefings", "generation_provider")
