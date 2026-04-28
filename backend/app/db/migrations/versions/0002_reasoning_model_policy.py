"""Add reasoning and model policy fields.

Revision ID: 0002_reasoning_model_policy
Revises: 0001_initial_schema
Create Date: 2026-04-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "0002_reasoning_model_policy"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    model_config_columns = _columns(inspector, "model_configs")
    interaction_columns = _columns(inspector, "tutor_interactions")

    if "reasoning_policy" not in model_config_columns:
        op.add_column(
            "model_configs",
            sa.Column(
                "reasoning_policy",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
        )
    if "selected_provider" not in interaction_columns:
        op.add_column(
            "tutor_interactions",
            sa.Column("selected_provider", sa.String(length=50), nullable=True),
        )
    if "selected_model" not in interaction_columns:
        op.add_column(
            "tutor_interactions",
            sa.Column("selected_model", sa.String(length=100), nullable=True),
        )
    if "reasoning_effort_used" not in interaction_columns:
        op.add_column(
            "tutor_interactions",
            sa.Column(
                "reasoning_effort_used",
                sa.String(length=20),
                nullable=False,
                server_default="none",
            ),
        )
    if "max_output_tokens" not in interaction_columns:
        op.add_column(
            "tutor_interactions",
            sa.Column("max_output_tokens", sa.Integer(), nullable=True),
        )
    if "official_question_snapshot_json" not in interaction_columns:
        op.add_column(
            "tutor_interactions",
            sa.Column(
                "official_question_snapshot_json",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
        )


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    model_config_columns = _columns(inspector, "model_configs")
    interaction_columns = _columns(inspector, "tutor_interactions")

    for column_name in (
        "official_question_snapshot_json",
        "max_output_tokens",
        "reasoning_effort_used",
        "selected_model",
        "selected_provider",
    ):
        if column_name in interaction_columns:
            op.drop_column("tutor_interactions", column_name)

    for column_name in ("reasoning_policy",):
        if column_name in model_config_columns:
            op.drop_column("model_configs", column_name)


def _columns(inspector, table_name: str) -> set[str]:
    return {column["name"] for column in inspector.get_columns(table_name)}
