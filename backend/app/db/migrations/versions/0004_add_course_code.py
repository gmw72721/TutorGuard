"""Add optional course code to courses.

Revision ID: 0004_add_course_code
Revises: 0003_repair_reasoning_cols
Create Date: 2026-04-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_add_course_code"
down_revision: str | None = "0003_repair_reasoning_cols"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("courses", sa.Column("course_code", sa.String(length=50), nullable=True))


def downgrade() -> None:
    op.drop_column("courses", "course_code")
