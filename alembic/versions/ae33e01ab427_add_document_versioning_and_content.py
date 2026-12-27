"""Add document versioning and content

Revision ID: ae33e01ab427
Revises: 4296834df007
Create Date: 2026-12-26 14:41:25.028189

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ae33e01ab427'
down_revision: Union[str, Sequence[str], None] = '4296834df007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add columns temporarily allowing NULL.
    op.add_column('documents', sa.Column('version', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('status', sa.String(20), nullable=True))
    op.add_column('documents', sa.Column('content', sa.Text(), nullable=True))

    # 2. Preserve and backfill existing rows.
    op.execute("UPDATE documents SET version = 1, status = 'active', content = description")

    # 3. Enforce final schema using SQLite-compatible batch mode.
    with op.batch_alter_table('documents') as batch_op:
        batch_op.alter_column('version', existing_type=sa.Integer(), nullable=False)
        batch_op.alter_column('status', existing_type=sa.String(20), nullable=False)
        batch_op.alter_column('content', existing_type=sa.Text(), nullable=False)
        batch_op.create_check_constraint('ck_documents_status', "status IN ('active', 'superseded')")
        batch_op.create_unique_constraint(
            'uq_documents_version_application_name',
            ['version', 'application_id', 'name'],
        )


def downgrade() -> None:
    with op.batch_alter_table('documents') as batch_op:
        batch_op.drop_constraint('uq_documents_version_application_name', type_='unique')
        batch_op.drop_constraint('ck_documents_status', type_='check')
        batch_op.drop_column('content')
        batch_op.drop_column('status')
        batch_op.drop_column('version')
