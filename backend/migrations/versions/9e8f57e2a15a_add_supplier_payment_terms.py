"""add supplier payment terms

Revision ID: 9e8f57e2a15a
Revises: c732d339b7b9
Create Date: 2026-12-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9e8f57e2a15a"
down_revision: Union[str, Sequence[str], None] = "c732d339b7b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "suppliers",
        sa.Column(
            "payment_terms",
            sa.String(length=30),
            server_default="Cash",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("suppliers", "payment_terms")
