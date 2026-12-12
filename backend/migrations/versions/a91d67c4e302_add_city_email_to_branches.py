"""add city and email to branches

Revision ID: a91d67c4e302
Revises: 9e8f57e2a15a
Create Date: 2026-12-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a91d67c4e302"
down_revision: Union[str, Sequence[str], None] = "9e8f57e2a15a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "branches",
        sa.Column("city", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "branches",
        sa.Column("email", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("branches", "email")
    op.drop_column("branches", "city")
