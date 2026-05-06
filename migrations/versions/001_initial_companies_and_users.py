"""Initial migration - companies and users.

Revision ID: 001
Revises:
Create Date: 2026-03-30

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create companies table
    op.create_table(
        'companies',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create company_line_channels table
    op.create_table(
        'company_line_channels',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('company_id', sa.Integer(), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('line_bot_user_id', sa.String(255), unique=True, nullable=False),
        sa.Column('channel_id', sa.String(255), nullable=False),
        sa.Column('channel_secret', sa.String(255), nullable=False),
        sa.Column('channel_access_token', sa.Text(), nullable=False),
        sa.Column('liff_id', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('company_id', sa.Integer(), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('line_user_id', sa.String(255), nullable=True),
        sa.Column('email', sa.String(255), nullable=True),
        sa.Column('password_hash', sa.String(255), nullable=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('role', sa.Enum('admin', 'manager', 'employee', name='userrole'), default='employee'),
        sa.Column('department', sa.String(255), nullable=True),
        sa.Column('title', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes
    op.create_index('ix_users_company_id', 'users', ['company_id'])
    op.create_index('ix_users_line_user_id', 'users', ['line_user_id'])
    op.create_index('ix_company_line_channels_company_id', 'company_line_channels', ['company_id'])
    op.create_index('ix_company_line_channels_line_bot_user_id', 'company_line_channels', ['line_bot_user_id'])


def downgrade() -> None:
    op.drop_index('ix_company_line_channels_line_bot_user_id', table_name='company_line_channels')
    op.drop_index('ix_company_line_channels_company_id', table_name='company_line_channels')
    op.drop_index('ix_users_line_user_id', table_name='users')
    op.drop_index('ix_users_company_id', table_name='users')
    op.drop_table('users')
    op.drop_table('company_line_channels')
    op.drop_table('companies')
