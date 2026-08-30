"""create initial schema

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-08-30 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create payment_events table
    op.create_table(
        'payment_events',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('provider_event_id', sa.String(length=255), nullable=False),
        sa.Column('provider', sa.String(length=64), nullable=False, server_default='razorpay'),
        sa.Column('event_type', sa.String(length=128), nullable=False),
        sa.Column('payment_id', sa.String(length=255), nullable=False),
        sa.Column('customer_id', sa.String(length=255), nullable=True),
        sa.Column('amount_paise', sa.BigInteger(), nullable=False),
        sa.Column('currency', sa.String(length=10), nullable=False, server_default='INR'),
        sa.Column('payment_method', sa.String(length=64), nullable=True),
        sa.Column('payment_status', sa.String(length=64), nullable=False),
        sa.Column('failure_code', sa.String(length=128), nullable=True),
        sa.Column('failure_reason', sa.String(length=512), nullable=True),
        sa.Column('raw_payload', sa.JSON(), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_payment_events_customer_id'), 'payment_events', ['customer_id'], unique=False)
    op.create_index(op.f('ix_payment_events_event_type'), 'payment_events', ['event_type'], unique=False)
    op.create_index(op.f('ix_payment_events_payment_id'), 'payment_events', ['payment_id'], unique=False)
    op.create_index(op.f('ix_payment_events_provider_event_id'), 'payment_events', ['provider_event_id'], unique=True)

    # 2. Create recovery_cases table
    op.create_table(
        'recovery_cases',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('payment_event_id', sa.Integer(), nullable=False),
        sa.Column('payment_id', sa.String(length=255), nullable=False),
        sa.Column('customer_id', sa.String(length=255), nullable=True),
        sa.Column('amount_at_risk_paise', sa.BigInteger(), nullable=False),
        sa.Column('case_status', sa.String(length=64), nullable=False, server_default='DETECTED'),
        sa.Column('recovery_priority', sa.String(length=32), nullable=True),
        sa.Column('diagnosis', sa.Text(), nullable=True),
        sa.Column('diagnosis_confidence', sa.Float(), nullable=True),
        sa.Column('recommended_action', sa.String(length=255), nullable=True),
        sa.Column('recovery_attempt_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('recovered_amount_paise', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['payment_event_id'], ['payment_events.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('payment_event_id')
    )
    op.create_index(op.f('ix_recovery_cases_case_status'), 'recovery_cases', ['case_status'], unique=False)
    op.create_index(op.f('ix_recovery_cases_customer_id'), 'recovery_cases', ['customer_id'], unique=False)
    op.create_index(op.f('ix_recovery_cases_payment_event_id'), 'recovery_cases', ['payment_event_id'], unique=True)
    op.create_index(op.f('ix_recovery_cases_payment_id'), 'recovery_cases', ['payment_id'], unique=False)

    # 3. Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('case_id', sa.Integer(), nullable=True),
        sa.Column('action_type', sa.String(length=128), nullable=False),
        sa.Column('actor', sa.String(length=64), nullable=False, server_default='SYSTEM'),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['case_id'], ['recovery_cases.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_logs_action_type'), 'audit_logs', ['action_type'], unique=False)
    op.create_index(op.f('ix_audit_logs_case_id'), 'audit_logs', ['case_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_audit_logs_case_id'), table_name='audit_logs')
    op.drop_index(op.f('ix_audit_logs_action_type'), table_name='audit_logs')
    op.drop_table('audit_logs')

    op.drop_index(op.f('ix_recovery_cases_payment_id'), table_name='recovery_cases')
    op.drop_index(op.f('ix_recovery_cases_payment_event_id'), table_name='recovery_cases')
    op.drop_index(op.f('ix_recovery_cases_customer_id'), table_name='recovery_cases')
    op.drop_index(op.f('ix_recovery_cases_case_status'), table_name='recovery_cases')
    op.drop_table('recovery_cases')

    op.drop_index(op.f('ix_payment_events_provider_event_id'), table_name='payment_events')
    op.drop_index(op.f('ix_payment_events_payment_id'), table_name='payment_events')
    op.drop_index(op.f('ix_payment_events_event_type'), table_name='payment_events')
    op.drop_index(op.f('ix_payment_events_customer_id'), table_name='payment_events')
    op.drop_table('payment_events')
