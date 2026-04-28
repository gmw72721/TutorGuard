"""Add tutor voice quality metadata.

Revision ID: 0008_add_voice_quality_metadata
Revises: 0007_add_analytics_metadata
Create Date: 2026-04-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008_add_voice_quality_metadata"
down_revision: str | None = "0007_add_analytics_metadata"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tutor_interactions",
        sa.Column("voice_quality_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column(
            "repeated_response_detected",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column(
            "policy_jargon_detected",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("tutor_interactions", "policy_jargon_detected")
    op.drop_column("tutor_interactions", "repeated_response_detected")
    op.drop_column("tutor_interactions", "voice_quality_json")
