"""Add case_metadata column to cases table

Revision ID: 0003
Revises: 0002
Create Date: 2025-09-23 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add case_metadata JSON column to cases table
    op.add_column('cases', sa.Column('case_metadata', postgresql.JSON(astext_type=sa.Text()), nullable=True, default={}))


def downgrade() -> None:
    # Drop case_metadata column from cases table
    op.drop_column('cases', 'case_metadata')
