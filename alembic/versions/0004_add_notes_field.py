"""Add notes field to cases table

Revision ID: 0004
Revises: 0003
Create Date: 2025-09-23 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add notes column to cases table
    op.add_column('cases', sa.Column('notes', sa.Text(), nullable=True))


def downgrade() -> None:
    # Drop notes column from cases table
    op.drop_column('cases', 'notes')