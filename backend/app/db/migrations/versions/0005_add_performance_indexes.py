"""Add indexes for common list filters and timing views.

Revision ID: 0005_add_performance_indexes
Revises: 0004_add_course_code
Create Date: 2026-04-26
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005_add_performance_indexes"
down_revision: str | None = "0004_add_course_code"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("ix_courses_deleted_at", "courses", ["deleted_at"])
    op.create_index("ix_assignments_deleted_at", "assignments", ["deleted_at"])
    op.create_index("ix_questions_deleted_at", "questions", ["deleted_at"])
    op.create_index("ix_materials_deleted_at", "materials", ["deleted_at"])
    op.create_index("ix_tutor_interactions_course_id", "tutor_interactions", ["course_id"])
    op.create_index("ix_tutor_interactions_assignment_id", "tutor_interactions", ["assignment_id"])
    op.create_index("ix_tutor_interactions_created_at", "tutor_interactions", ["created_at"])
    op.create_index("ix_tutor_interactions_deleted_at", "tutor_interactions", ["deleted_at"])
    op.create_index("ix_model_configs_active", "model_configs", ["active"])
    op.create_index(
        "ix_question_policy_warnings_question_id",
        "question_policy_warnings",
        ["question_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_question_policy_warnings_question_id", table_name="question_policy_warnings")
    op.drop_index("ix_model_configs_active", table_name="model_configs")
    op.drop_index("ix_tutor_interactions_deleted_at", table_name="tutor_interactions")
    op.drop_index("ix_tutor_interactions_created_at", table_name="tutor_interactions")
    op.drop_index("ix_tutor_interactions_assignment_id", table_name="tutor_interactions")
    op.drop_index("ix_tutor_interactions_course_id", table_name="tutor_interactions")
    op.drop_index("ix_materials_deleted_at", table_name="materials")
    op.drop_index("ix_questions_deleted_at", table_name="questions")
    op.drop_index("ix_assignments_deleted_at", table_name="assignments")
    op.drop_index("ix_courses_deleted_at", table_name="courses")
