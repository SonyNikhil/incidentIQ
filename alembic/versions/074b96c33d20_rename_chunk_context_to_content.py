"""Rename chunk context to content

Revision ID: 074b96c33d20
Revises: 8aaa8792f047
Create Date: 2026-12-27 14:29:16.931367

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '074b96c33d20'
down_revision: Union[str, Sequence[str], None] = '8aaa8792f047'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("document_chunks") as batch_op:
        batch_op.alter_column(
            "context",
            new_column_name="content",
            existing_type=sa.Text(),
            existing_nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("document_chunks") as batch_op:
        batch_op.alter_column(
            "content",
            new_column_name="context",
            existing_type=sa.Text(),
            existing_nullable=False,
        )
