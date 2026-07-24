"""add thread_id and jira_key to workflows

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-07-23 00:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("workflows", sa.Column("thread_id", sa.String(100), nullable=True))
    op.add_column("workflows", sa.Column("jira_key", sa.String(50), nullable=True))
    op.create_index(op.f("ix_workflows_thread_id"), "workflows", ["thread_id"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_workflows_thread_id"), table_name="workflows")
    op.drop_column("workflows", "jira_key")
    op.drop_column("workflows", "thread_id")
