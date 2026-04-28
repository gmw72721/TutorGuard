"""Add analytics metadata columns to tutor interactions.

Revision ID: 0007_add_analytics_metadata
Revises: 0006_composite_indexes
Create Date: 2026-04-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_add_analytics_metadata"
down_revision: str | None = "0006_composite_indexes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tutor_interactions",
        sa.Column(
            "adaptive_response_decision_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("tutoring_stage", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("disclosure_limits_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("student_state", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column(
            "misconception_tags_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("struggle_drivers_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("unresolved", sa.Boolean(), nullable=True),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("violation_reason", sa.String(length=255), nullable=True),
    )
    op.create_index(
        "ix_tutor_interactions_tutoring_stage",
        "tutor_interactions",
        ["tutoring_stage"],
    )


def downgrade() -> None:
    op.drop_index("ix_tutor_interactions_tutoring_stage", table_name="tutor_interactions")
    op.drop_column("tutor_interactions", "violation_reason")
    op.drop_column("tutor_interactions", "unresolved")
    op.drop_column("tutor_interactions", "struggle_drivers_json")
    op.drop_column("tutor_interactions", "misconception_tags_json")
    op.drop_column("tutor_interactions", "student_state")
    op.drop_column("tutor_interactions", "disclosure_limits_json")
    op.drop_column("tutor_interactions", "tutoring_stage")
    op.drop_column("tutor_interactions", "adaptive_response_decision_json")
