"""SQLAlchemy models for the TutorGuard MVP."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    def soft_delete(self, reason: str | None = None) -> None:
        self.deleted_at = datetime.now(UTC)
        self.deleted_reason = reason


class Course(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "courses"
    __table_args__ = (Index("ix_courses_deleted_at", "deleted_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    course_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    term_label: Mapped[str | None] = mapped_column(String(100), nullable=True)

    assignments: Mapped[list[Assignment]] = relationship(
        back_populates="course", cascade="save-update, merge"
    )
    materials: Mapped[list[Material]] = relationship(back_populates="course")
    vector_stores: Mapped[list[VectorStore]] = relationship(back_populates="course")
    interactions: Mapped[list[TutorInteraction]] = relationship(back_populates="course")

    def soft_delete(self, reason: str | None = None) -> None:
        super().soft_delete(reason)
        for assignment in self.assignments:
            assignment.soft_delete(reason)


class Assignment(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "assignments"
    __table_args__ = (
        CheckConstraint("default_help_level >= 1 AND default_help_level <= 4"),
        Index("ix_assignments_course_id", "course_id"),
        Index("ix_assignments_deleted_at", "deleted_at"),
        Index("ix_assignments_course_deleted", "course_id", "deleted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("courses.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    default_help_level: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    course: Mapped[Course] = relationship(back_populates="assignments")
    questions: Mapped[list[Question]] = relationship(
        back_populates="assignment", cascade="save-update, merge"
    )
    materials: Mapped[list[Material]] = relationship(back_populates="assignment")
    vector_stores: Mapped[list[VectorStore]] = relationship(back_populates="assignment")
    interactions: Mapped[list[TutorInteraction]] = relationship(back_populates="assignment")

    def soft_delete(self, reason: str | None = None) -> None:
        super().soft_delete(reason)
        for question in self.questions:
            question.soft_delete(reason)


class Question(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(
            "help_level_override IS NULL OR (help_level_override >= 1 AND help_level_override <= 4)"
        ),
        Index("ix_questions_assignment_id", "assignment_id"),
        Index("ix_questions_deleted_at", "deleted_at"),
        Index("ix_questions_assignment_deleted", "assignment_id", "deleted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("assignments.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    detected_question_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    detected_question_type_confidence: Mapped[float | None] = mapped_column(nullable=True)
    detected_skills_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    likely_course_topics_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    help_level_override: Mapped[int | None] = mapped_column(Integer, nullable=True)
    control_policy_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    policy_warnings_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    professor_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    assignment: Mapped[Assignment] = relationship(back_populates="questions")
    materials: Mapped[list[Material]] = relationship(back_populates="question")
    interactions: Mapped[list[TutorInteraction]] = relationship(back_populates="question")
    policy_warnings: Mapped[list[QuestionPolicyWarning]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )


class Material(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "materials"
    __table_args__ = (
        Index("ix_materials_course_id", "course_id"),
        Index("ix_materials_assignment_id", "assignment_id"),
        Index("ix_materials_question_id", "question_id"),
        Index("ix_materials_deleted_at", "deleted_at"),
        Index("ix_materials_course_deleted", "course_id", "deleted_at"),
        Index("ix_materials_assignment_deleted", "assignment_id", "deleted_at"),
        Index("ix_materials_question_deleted", "question_id", "deleted_at"),
        Index("ix_materials_openai_file_id", "openai_file_id"),
        Index("ix_materials_openai_vector_store_id", "openai_vector_store_id"),
        Index("ix_materials_retrieval_enabled", "retrieval_enabled"),
        Index("ix_materials_processing_status", "processing_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("courses.id"), nullable=True)
    assignment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("assignments.id"), nullable=True
    )
    question_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("questions.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    material_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    visibility_scope: Mapped[str] = mapped_column(String(50), nullable=False)
    allowed_help_levels_json: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    allowed_use_modes_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    professor_approval_status: Mapped[str] = mapped_column(String(50), nullable=False)
    student_exposure_policy: Mapped[str] = mapped_column(String(80), nullable=False)
    openai_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    openai_vector_store_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    openai_vector_store_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    upload_status: Mapped[str] = mapped_column(String(50), nullable=False, default="not_uploaded")
    processing_status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="not_started"
    )
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    retrieval_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    retrieval_last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    retrieval_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    openai_attributes_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    course: Mapped[Course | None] = relationship(back_populates="materials")
    assignment: Mapped[Assignment | None] = relationship(back_populates="materials")
    question: Mapped[Question | None] = relationship(back_populates="materials")


class VectorStore(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "vector_stores"
    __table_args__ = (
        Index("ix_vector_stores_course_id", "course_id"),
        Index("ix_vector_stores_assignment_id", "assignment_id"),
        Index("ix_vector_stores_openai_vector_store_id", "openai_vector_store_id", unique=True),
        CheckConstraint("scope IN ('course', 'assignment')"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("courses.id"), nullable=True)
    assignment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("assignments.id"), nullable=True
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="openai")
    openai_vector_store_id: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    scope: Mapped[str] = mapped_column(String(50), nullable=False)

    course: Mapped[Course | None] = relationship(back_populates="vector_stores")
    assignment: Mapped[Assignment | None] = relationship(back_populates="vector_stores")


class TutorInteraction(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "tutor_interactions"
    __table_args__ = (
        Index("ix_tutor_interactions_course_id", "course_id"),
        Index("ix_tutor_interactions_assignment_id", "assignment_id"),
        Index("ix_tutor_interactions_question_student", "question_id", "simulated_student_id"),
        Index("ix_tutor_interactions_created_at", "created_at"),
        Index("ix_tutor_interactions_deleted_at", "deleted_at"),
        Index("ix_tutor_interactions_session_id", "session_id"),
        Index("ix_tutor_interactions_tutoring_stage", "tutoring_stage"),
        Index("ix_tutor_interactions_course_deleted", "course_id", "deleted_at"),
        Index("ix_tutor_interactions_assignment_deleted", "assignment_id", "deleted_at"),
        Index("ix_tutor_interactions_question_deleted", "question_id", "deleted_at"),
        Index(
            "ix_tutor_interactions_question_student_deleted",
            "question_id",
            "simulated_student_id",
            "deleted_at",
        ),
        Index("ix_tutor_interactions_deleted_created", "deleted_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("courses.id"), nullable=False)
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("assignments.id"), nullable=False)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("questions.id"), nullable=False)
    simulated_student_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    turn_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    previous_interaction_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tutor_interactions.id"), nullable=True
    )
    followup_depth: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_session_final_turn: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    student_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    tutor_response: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_tutor_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    effective_help_level: Mapped[int] = mapped_column(Integer, nullable=False)
    applied_help_level_after_downgrade: Mapped[int] = mapped_column(Integer, nullable=False)
    downgraded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    downgrade_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    answer_seeking_count_current_request: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    answer_seeking_count_recent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    intent_analysis_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    policy_decision_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    adaptive_response_decision_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )
    tutoring_stage: Mapped[str | None] = mapped_column(String(100), nullable=True)
    disclosure_limits_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    student_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    misconception_tags_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    struggle_drivers_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    unresolved: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    progress_state_before: Mapped[str | None] = mapped_column(String(50), nullable=True)
    progress_state_after: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resolved_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    student_submitted_attempt_after_hint: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    needed_more_help_after_response: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    requested_help_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    allowed_help_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    blocked_help_reason: Mapped[str | None] = mapped_column(String(120), nullable=True)
    violation_prevented: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    violation_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    voice_quality_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    repeated_response_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    policy_jargon_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    llm_calls_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped_llm: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    skip_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estimated_input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    selected_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    selected_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reasoning_effort_used: Mapped[str] = mapped_column(String(20), nullable=False, default="none")
    max_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    file_search_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    file_search_results_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    file_search_max_results: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retrieval_skipped_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    official_question_snapshot_json: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    provider_used: Mapped[str] = mapped_column(String(50), nullable=False)
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)

    course: Mapped[Course] = relationship(back_populates="interactions")
    assignment: Mapped[Assignment] = relationship(back_populates="interactions")
    question: Mapped[Question] = relationship(back_populates="interactions")


class ModelConfig(Base, TimestampMixin):
    __tablename__ = "model_configs"
    __table_args__ = (Index("ix_model_configs_active", "active"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    tutor_response_provider: Mapped[str] = mapped_column(String(50), nullable=False, default="mock")
    tutor_response_model: Mapped[str] = mapped_column(
        String(100), nullable=False, default="mock-tutor"
    )
    control_generator_provider: Mapped[str] = mapped_column(
        String(50), nullable=False, default="mock"
    )
    control_generator_model: Mapped[str] = mapped_column(
        String(100), nullable=False, default="mock-control-generator"
    )
    reasoning_policy: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class QuestionPolicyWarning(Base, TimestampMixin):
    __tablename__ = "question_policy_warnings"
    __table_args__ = (Index("ix_question_policy_warnings_question_id", "question_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("questions.id"), nullable=False)
    warning_code: Mapped[str] = mapped_column(String(100), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(50), nullable=False)

    question: Mapped[Question] = relationship(back_populates="policy_warnings")
