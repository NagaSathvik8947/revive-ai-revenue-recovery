"""add intelligence fields to recovery_cases

Revision ID: 002_intelligence_fields
Revises: 001_initial_schema
Create Date: 2026-08-30 17:26:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '002_intelligence_fields'
down_revision: Union[str, None] = '001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('recovery_cases', sa.Column('diagnosis_category', sa.String(length=64), nullable=True))
    op.add_column('recovery_cases', sa.Column('reasoning_summary', sa.Text(), nullable=True))
    op.add_column('recovery_cases', sa.Column('requires_human_review', sa.Boolean(), server_default='0', nullable=False))
    op.create_index(op.f('ix_recovery_cases_diagnosis_category'), 'recovery_cases', ['diagnosis_category'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_recovery_cases_diagnosis_category'), table_name='recovery_cases')
    op.drop_column('recovery_cases', 'requires_human_review')
    op.drop_column('recovery_cases', 'reasoning_summary')
    op.drop_column('recovery_cases', 'diagnosis_category')
