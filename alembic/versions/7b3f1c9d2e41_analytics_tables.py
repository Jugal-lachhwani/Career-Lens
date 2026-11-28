"""analytics tables (jobs_raw, job_features)

Revision ID: 7b3f1c9d2e41
Revises: 419a8c2422d0
Create Date: 2026-11-28
"""
from typing import Sequence, Union

from alembic import op

from src.Postres.models import JobFeatures, JobRaw

revision: str = '7b3f1c9d2e41'
down_revision: Union[str, Sequence[str], None] = '419a8c2422d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the analytics tables if create_table.py has not already done so."""
    for model in (JobRaw, JobFeatures):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for model in (JobFeatures, JobRaw):
        model.__table__.drop(op.get_bind(), checkfirst=True)
