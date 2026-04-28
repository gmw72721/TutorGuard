"""Add analytics session, outcome, and requested-help metadata.

Revision ID: 0009_add_analytics_session_outcome_fields
Revises: 0008_add_voice_quality_metadata
Create Date: 2026-04-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_add_analytics_session_outcome_fields"
down_revision: str | None = "0008_add_voice_quality_metadata"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tutor_interactions", sa.Column("session_id", sa.String(length=64), nullable=True)
    )
    op.add_column("tutor_interactions", sa.Column("turn_index", sa.Integer(), nullable=True))
    op.add_column(
        "tutor_interactions",
        sa.Column("previous_interaction_id", sa.Uuid(), nullable=True),
    )
    op.add_column("tutor_interactions", sa.Column("followup_depth", sa.Integer(), nullable=True))
    op.add_column(
        "tutor_interactions",
        sa.Column(
            "is_session_final_turn",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("progress_state_before", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "tutor_interactions", sa.Column("progress_state_after", sa.String(length=50), nullable=True)
    )
    op.add_column(
        "tutor_interactions", sa.Column("resolved_status", sa.String(length=50), nullable=True)
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("student_submitted_attempt_after_hint", sa.Boolean(), nullable=True),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("needed_more_help_after_response", sa.Boolean(), nullable=True),
    )
    op.add_column(
        "tutor_interactions", sa.Column("requested_help_type", sa.String(length=80), nullable=True)
    )
    op.add_column(
        "tutor_interactions", sa.Column("allowed_help_type", sa.String(length=80), nullable=True)
    )
    op.add_column(
        "tutor_interactions", sa.Column("blocked_help_reason", sa.String(length=120), nullable=True)
    )
    op.create_foreign_key(
        "fk_tutor_interactions_previous_interaction_id",
        "tutor_interactions",
        "tutor_interactions",
        ["previous_interaction_id"],
        ["id"],
    )
    op.create_index("ix_tutor_interactions_session_id", "tutor_interactions", ["session_id"])


def downgrade() -> None:
    op.drop_index("ix_tutor_interactions_session_id", table_name="tutor_interactions")
    op.drop_constraint(
        "fk_tutor_interactions_previous_interaction_id",
        "tutor_interactions",
        type_="foreignkey",
    )
    op.drop_column("tutor_interactions", "blocked_help_reason")
    op.drop_column("tutor_interactions", "allowed_help_type")
    op.drop_column("tutor_interactions", "requested_help_type")
    op.drop_column("tutor_interactions", "needed_more_help_after_response")
    op.drop_column("tutor_interactions", "student_submitted_attempt_after_hint")
    op.drop_column("tutor_interactions", "resolved_status")
    op.drop_column("tutor_interactions", "progress_state_after")
    op.drop_column("tutor_interactions", "progress_state_before")
    op.drop_column("tutor_interactions", "is_session_final_turn")
    op.drop_column("tutor_interactions", "followup_depth")
    op.drop_column("tutor_interactions", "previous_interaction_id")
    op.drop_column("tutor_interactions", "turn_index")
    op.drop_column("tutor_interactions", "session_id")
