"""Attendance models migration.

Revision ID: 002
Revises: 001
Create Date: 2026-03-30

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create attendance_locations table
    op.create_table(
        'attendance_locations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('company_id', sa.Integer(), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('lat', sa.Numeric(10, 8), nullable=False),
        sa.Column('lng', sa.Numeric(11, 8), nullable=False),
        sa.Column('radius_meters', sa.Integer(), nullable=False, default=100),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create attendance_records table
    op.create_table(
        'attendance_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('company_id', sa.Integer(), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('event_type', sa.Enum('CHECK_IN', 'WORK_LEAVE', 'WORK_RETURN', 'CHECK_OUT', name='attendanceeventtype'), nullable=False),
        sa.Column('source', sa.Enum('LIFF', 'WEB', name='attendancesource'), nullable=False),
        sa.Column('lat', sa.Numeric(10, 8), nullable=True),
        sa.Column('lng', sa.Numeric(11, 8), nullable=True),
        sa.Column('is_valid_location', sa.Boolean(), nullable=True),
        sa.Column('location_id', sa.Integer(), sa.ForeignKey('attendance_locations.id'), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('recorded_at', sa.DateTime(), default=sa.func.now()),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create approval_chains table
    op.create_table(
        'approval_chains',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('company_id', sa.Integer(), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create approval_chain_steps table
    op.create_table(
        'approval_chain_steps',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('chain_id', sa.Integer(), sa.ForeignKey('approval_chains.id', ondelete='CASCADE'), nullable=False),
        sa.Column('step_order', sa.Integer(), nullable=False),
        sa.Column('approver_type', sa.Enum('SPECIFIC_USER', 'ROLE', name='approvertype'), nullable=False),
        sa.Column('approver_user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('approver_role', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create leave_requests table
    op.create_table(
        'leave_requests',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('company_id', sa.Integer(), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('chain_id', sa.Integer(), sa.ForeignKey('approval_chains.id'), nullable=True),
        sa.Column('leave_type', sa.Enum('ANNUAL', 'SICK', 'PERSONAL', 'OTHER', name='leavetype'), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('current_step', sa.Integer(), default=0),
        sa.Column('status', sa.Enum('PENDING', 'APPROVED', 'REJECTED', name='leavestatus'), default='PENDING'),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create leave_approvals table
    op.create_table(
        'leave_approvals',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('leave_request_id', sa.Integer(), sa.ForeignKey('leave_requests.id', ondelete='CASCADE'), nullable=False),
        sa.Column('step_order', sa.Integer(), nullable=False),
        sa.Column('approver_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('action', sa.Enum('APPROVE', 'REJECT', name='approvalaction'), nullable=False),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes
    op.create_index('ix_attendance_locations_company_id', 'attendance_locations', ['company_id'])
    op.create_index('ix_attendance_locations_user_id', 'attendance_locations', ['user_id'])
    op.create_index('ix_attendance_records_company_id', 'attendance_records', ['company_id'])
    op.create_index('ix_attendance_records_user_id', 'attendance_records', ['user_id'])
    op.create_index('ix_attendance_records_recorded_at', 'attendance_records', ['recorded_at'])
    op.create_index('ix_approval_chains_company_id', 'approval_chains', ['company_id'])
    op.create_index('ix_approval_chain_steps_chain_id', 'approval_chain_steps', ['chain_id'])
    op.create_index('ix_leave_requests_company_id', 'leave_requests', ['company_id'])
    op.create_index('ix_leave_requests_user_id', 'leave_requests', ['user_id'])
    op.create_index('ix_leave_requests_status', 'leave_requests', ['status'])
    op.create_index('ix_leave_approvals_leave_request_id', 'leave_approvals', ['leave_request_id'])


def downgrade() -> None:
    op.drop_index('ix_leave_approvals_leave_request_id', table_name='leave_approvals')
    op.drop_index('ix_leave_requests_status', table_name='leave_requests')
    op.drop_index('ix_leave_requests_user_id', table_name='leave_requests')
    op.drop_index('ix_leave_requests_company_id', table_name='leave_requests')
    op.drop_index('ix_approval_chain_steps_chain_id', table_name='approval_chain_steps')
    op.drop_index('ix_approval_chains_company_id', table_name='approval_chains')
    op.drop_index('ix_attendance_records_recorded_at', table_name='attendance_records')
    op.drop_index('ix_attendance_records_user_id', table_name='attendance_records')
    op.drop_index('ix_attendance_records_company_id', table_name='attendance_records')
    op.drop_index('ix_attendance_locations_user_id', table_name='attendance_locations')
    op.drop_index('ix_attendance_locations_company_id', table_name='attendance_locations')

    op.drop_table('leave_approvals')
    op.drop_table('leave_requests')
    op.drop_table('approval_chain_steps')
    op.drop_table('approval_chains')
    op.drop_table('attendance_records')
    op.drop_table('attendance_locations')
