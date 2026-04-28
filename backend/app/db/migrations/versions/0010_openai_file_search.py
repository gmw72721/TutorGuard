"""Add OpenAI File Search retrieval metadata.

Revision ID: 0010_openai_file_search
Revises: 0009_add_analytics_session_outcome_fields, 0009_remove_old_level_1
Create Date: 2026-04-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010_openai_file_search"
down_revision: str | tuple[str, str] | None = (
    "0009_add_analytics_session_outcome_fields",
    "0009_remove_old_level_1",
)
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "vector_stores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("course_id", sa.Uuid(), nullable=True),
        sa.Column("assignment_id", sa.Uuid(), nullable=True),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("openai_vector_store_id", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("scope", sa.String(length=50), nullable=False),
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
        sa.CheckConstraint("scope IN ('course', 'assignment')"),
        sa.ForeignKeyConstraint(["assignment_id"], ["assignments.id"]),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("openai_vector_store_id"),
    )
    op.create_index("ix_vector_stores_course_id", "vector_stores", ["course_id"])
    op.create_index("ix_vector_stores_assignment_id", "vector_stores", ["assignment_id"])
    op.create_index(
        "ix_vector_stores_openai_vector_store_id",
        "vector_stores",
        ["openai_vector_store_id"],
        unique=True,
    )

    op.add_column("materials", sa.Column("openai_file_id", sa.String(length=255), nullable=True))
    op.add_column(
        "materials", sa.Column("openai_vector_store_id", sa.String(length=255), nullable=True)
    )
    op.add_column(
        "materials",
        sa.Column("openai_vector_store_file_id", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "materials",
        sa.Column(
            "upload_status",
            sa.String(length=50),
            server_default="not_uploaded",
            nullable=False,
        ),
    )
    op.add_column(
        "materials",
        sa.Column(
            "processing_status",
            sa.String(length=50),
            server_default="not_started",
            nullable=False,
        ),
    )
    op.add_column("materials", sa.Column("file_size_bytes", sa.Integer(), nullable=True))
    op.add_column("materials", sa.Column("mime_type", sa.String(length=255), nullable=True))
    op.add_column(
        "materials", sa.Column("original_filename", sa.String(length=255), nullable=True)
    )
    op.add_column(
        "materials",
        sa.Column("retrieval_enabled", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "materials",
        sa.Column("retrieval_last_synced_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("materials", sa.Column("retrieval_error", sa.Text(), nullable=True))
    op.add_column(
        "materials",
        sa.Column("openai_attributes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_index("ix_materials_openai_file_id", "materials", ["openai_file_id"])
    op.create_index(
        "ix_materials_openai_vector_store_id", "materials", ["openai_vector_store_id"]
    )
    op.create_index("ix_materials_retrieval_enabled", "materials", ["retrieval_enabled"])
    op.create_index("ix_materials_processing_status", "materials", ["processing_status"])

    op.add_column(
        "tutor_interactions",
        sa.Column("file_search_used", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("file_search_results_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "tutor_interactions", sa.Column("file_search_max_results", sa.Integer(), nullable=True)
    )
    op.add_column(
        "tutor_interactions",
        sa.Column("retrieval_skipped_reason", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_index("ix_materials_processing_status", table_name="materials")
    op.drop_index("ix_materials_retrieval_enabled", table_name="materials")
    op.drop_index("ix_materials_openai_vector_store_id", table_name="materials")
    op.drop_index("ix_materials_openai_file_id", table_name="materials")
    op.drop_column("materials", "openai_attributes_json")
    op.drop_column("materials", "retrieval_error")
    op.drop_column("materials", "retrieval_last_synced_at")
    op.drop_column("materials", "retrieval_enabled")
    op.drop_column("materials", "original_filename")
    op.drop_column("materials", "mime_type")
    op.drop_column("materials", "file_size_bytes")
    op.drop_column("materials", "processing_status")
    op.drop_column("materials", "upload_status")
    op.drop_column("materials", "openai_vector_store_file_id")
    op.drop_column("materials", "openai_vector_store_id")
    op.drop_column("materials", "openai_file_id")

    op.drop_column("tutor_interactions", "retrieval_skipped_reason")
    op.drop_column("tutor_interactions", "file_search_max_results")
    op.drop_column("tutor_interactions", "file_search_results_count")
    op.drop_column("tutor_interactions", "file_search_used")

    op.drop_index("ix_vector_stores_openai_vector_store_id", table_name="vector_stores")
    op.drop_index("ix_vector_stores_assignment_id", table_name="vector_stores")
    op.drop_index("ix_vector_stores_course_id", table_name="vector_stores")
    op.drop_table("vector_stores")
