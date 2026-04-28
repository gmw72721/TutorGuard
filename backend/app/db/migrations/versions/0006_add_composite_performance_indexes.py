"""Add composite indexes for common filtered reads.

Revision ID: 0006_composite_indexes
Revises: 0005_add_performance_indexes
Create Date: 2026-04-27
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0006_composite_indexes"
down_revision: str | None = "0005_add_performance_indexes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_assignments_course_deleted",
        "assignments",
        ["course_id", "deleted_at"],
    )
    op.create_index(
        "ix_questions_assignment_deleted",
        "questions",
        ["assignment_id", "deleted_at"],
    )
    op.create_index(
        "ix_materials_course_deleted",
        "materials",
        ["course_id", "deleted_at"],
    )
    op.create_index(
        "ix_materials_assignment_deleted",
        "materials",
        ["assignment_id", "deleted_at"],
    )
    op.create_index(
        "ix_materials_question_deleted",
        "materials",
        ["question_id", "deleted_at"],
    )
    op.create_index(
        "ix_tutor_interactions_course_deleted",
        "tutor_interactions",
        ["course_id", "deleted_at"],
    )
    op.create_index(
        "ix_tutor_interactions_assignment_deleted",
        "tutor_interactions",
        ["assignment_id", "deleted_at"],
    )
    op.create_index(
        "ix_tutor_interactions_question_deleted",
        "tutor_interactions",
        ["question_id", "deleted_at"],
    )
    op.create_index(
        "ix_tutor_interactions_question_student_deleted",
        "tutor_interactions",
        ["question_id", "simulated_student_id", "deleted_at"],
    )
    op.create_index(
        "ix_tutor_interactions_deleted_created",
        "tutor_interactions",
        ["deleted_at", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_tutor_interactions_deleted_created", table_name="tutor_interactions")
    op.drop_index(
        "ix_tutor_interactions_question_student_deleted",
        table_name="tutor_interactions",
    )
    op.drop_index("ix_tutor_interactions_question_deleted", table_name="tutor_interactions")
    op.drop_index("ix_tutor_interactions_assignment_deleted", table_name="tutor_interactions")
    op.drop_index("ix_tutor_interactions_course_deleted", table_name="tutor_interactions")
    op.drop_index("ix_materials_question_deleted", table_name="materials")
    op.drop_index("ix_materials_assignment_deleted", table_name="materials")
    op.drop_index("ix_materials_course_deleted", table_name="materials")
    op.drop_index("ix_questions_assignment_deleted", table_name="questions")
    op.drop_index("ix_assignments_course_deleted", table_name="assignments")
