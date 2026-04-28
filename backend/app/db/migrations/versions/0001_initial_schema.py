"""Initial TutorGuard schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-04-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "courses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("term_label", sa.String(length=100), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_reason", sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "model_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("tutor_response_provider", sa.String(length=50), nullable=False),
        sa.Column("tutor_response_model", sa.String(length=100), nullable=False),
        sa.Column("control_generator_provider", sa.String(length=50), nullable=False),
        sa.Column("control_generator_model", sa.String(length=100), nullable=False),
        sa.Column(
            "reasoning_policy",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("course_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("default_help_level", sa.Integer(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_reason", sa.String(length=255), nullable=True),
        sa.CheckConstraint("default_help_level >= 1 AND default_help_level <= 4"),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("assignment_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("detected_question_type", sa.String(length=100), nullable=True),
        sa.Column("detected_question_type_confidence", sa.Float(), nullable=True),
        sa.Column("detected_skills_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "likely_course_topics_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        sa.Column("help_level_override", sa.Integer(), nullable=True),
        sa.Column(
            "control_policy_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "policy_warnings_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("professor_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_reason", sa.String(length=255), nullable=True),
        sa.CheckConstraint(
            "help_level_override IS NULL OR (help_level_override >= 1 AND help_level_override <= 4)"
        ),
        sa.ForeignKeyConstraint(["assignment_id"], ["assignments.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "materials",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("course_id", sa.Uuid(), nullable=True),
        sa.Column("assignment_id", sa.Uuid(), nullable=True),
        sa.Column("question_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("material_type", sa.String(length=50), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("visibility_scope", sa.String(length=50), nullable=False),
        sa.Column(
            "allowed_help_levels_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "allowed_use_modes_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("professor_approval_status", sa.String(length=50), nullable=False),
        sa.Column("student_exposure_policy", sa.String(length=80), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_reason", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["assignment_id"], ["assignments.id"]),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"]),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "question_policy_warnings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("warning_code", sa.String(length=100), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(length=50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "tutor_interactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("course_id", sa.Uuid(), nullable=False),
        sa.Column("assignment_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("simulated_student_id", sa.String(length=255), nullable=True),
        sa.Column("student_prompt", sa.Text(), nullable=False),
        sa.Column("tutor_response", sa.Text(), nullable=False),
        sa.Column("proposed_tutor_response", sa.Text(), nullable=True),
        sa.Column("effective_help_level", sa.Integer(), nullable=False),
        sa.Column("applied_help_level_after_downgrade", sa.Integer(), nullable=False),
        sa.Column("downgraded", sa.Boolean(), nullable=False),
        sa.Column("downgrade_reason", sa.String(length=100), nullable=True),
        sa.Column("answer_seeking_count_current_request", sa.Integer(), nullable=False),
        sa.Column("answer_seeking_count_recent", sa.Integer(), nullable=False),
        sa.Column(
            "intent_analysis_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "policy_decision_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("violation_prevented", sa.Boolean(), nullable=False),
        sa.Column("llm_calls_used", sa.Integer(), nullable=False),
        sa.Column("skipped_llm", sa.Boolean(), nullable=False),
        sa.Column("skip_reason", sa.String(length=255), nullable=True),
        sa.Column("estimated_input_tokens", sa.Integer(), nullable=True),
        sa.Column("estimated_output_tokens", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("selected_provider", sa.String(length=50), nullable=True),
        sa.Column("selected_model", sa.String(length=100), nullable=True),
        sa.Column("reasoning_effort_used", sa.String(length=20), nullable=False),
        sa.Column("max_output_tokens", sa.Integer(), nullable=True),
        sa.Column(
            "official_question_snapshot_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("provider_used", sa.String(length=50), nullable=False),
        sa.Column("model_used", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_reason", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["assignment_id"], ["assignments.id"]),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"]),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index("ix_assignments_course_id", "assignments", ["course_id"])
    op.create_index("ix_questions_assignment_id", "questions", ["assignment_id"])
    op.create_index("ix_materials_course_id", "materials", ["course_id"])
    op.create_index("ix_materials_assignment_id", "materials", ["assignment_id"])
    op.create_index("ix_materials_question_id", "materials", ["question_id"])
    op.create_index(
        "ix_tutor_interactions_question_student",
        "tutor_interactions",
        ["question_id", "simulated_student_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_tutor_interactions_question_student", table_name="tutor_interactions")
    op.drop_index("ix_materials_question_id", table_name="materials")
    op.drop_index("ix_materials_assignment_id", table_name="materials")
    op.drop_index("ix_materials_course_id", table_name="materials")
    op.drop_index("ix_questions_assignment_id", table_name="questions")
    op.drop_index("ix_assignments_course_id", table_name="assignments")
    op.drop_table("tutor_interactions")
    op.drop_table("question_policy_warnings")
    op.drop_table("materials")
    op.drop_table("questions")
    op.drop_table("assignments")
    op.drop_table("model_configs")
    op.drop_table("courses")
