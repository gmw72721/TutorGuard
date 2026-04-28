"""Interaction routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import Assignment, Course, Question, TutorInteraction
from app.db.session import get_db
from app.schemas.tutor import TutorInteractionRead, TutorInteractionSummary

router = APIRouter(tags=["interactions"])
DbSession = Annotated[Session, Depends(get_db)]
OptionalAssignmentIdQuery = Annotated[UUID | None, Query()]
OptionalCourseIdQuery = Annotated[UUID | None, Query()]
OptionalQuestionIdQuery = Annotated[UUID | None, Query()]


def _interaction_summary(row: dict) -> TutorInteractionSummary:
    intent = row["intent_analysis_json"].get("intent", "unknown")
    risk_level = row["intent_analysis_json"].get("risk_level", "low")
    return TutorInteractionSummary(
        id=row["id"],
        course_id=row["course_id"],
        assignment_id=row["assignment_id"],
        question_id=row["question_id"],
        simulated_student_id=row["simulated_student_id"],
        student_prompt=row["student_prompt"],
        tutor_response=row["tutor_response"],
        proposed_tutor_response=row["proposed_tutor_response"],
        effective_help_level=row["effective_help_level"],
        applied_help_level_after_downgrade=row["applied_help_level_after_downgrade"],
        downgraded=row["downgraded"],
        downgrade_reason=row["downgrade_reason"],
        answer_seeking_count_current_request=row["answer_seeking_count_current_request"],
        answer_seeking_count_recent=row["answer_seeking_count_recent"],
        intent_analysis_json=row["intent_analysis_json"],
        policy_decision_json=row["policy_decision_json"],
        adaptive_response_decision_json=row["adaptive_response_decision_json"],
        tutoring_stage=row["tutoring_stage"],
        disclosure_limits_json=row["disclosure_limits_json"],
        student_state=row["student_state"],
        misconception_tags_json=row["misconception_tags_json"],
        struggle_drivers_json=row["struggle_drivers_json"],
        unresolved=row["unresolved"],
        violation_prevented=row["violation_prevented"],
        violation_reason=row["violation_reason"],
        voice_quality_json=row["voice_quality_json"],
        repeated_response_detected=row["repeated_response_detected"],
        policy_jargon_detected=row["policy_jargon_detected"],
        selected_provider=row["selected_provider"],
        selected_model=row["selected_model"],
        reasoning_effort_used=row["reasoning_effort_used"],
        max_output_tokens=row["max_output_tokens"],
        llm_calls_used=row["llm_calls_used"],
        skipped_llm=row["skipped_llm"],
        skip_reason=row["skip_reason"],
        estimated_input_tokens=row["estimated_input_tokens"],
        estimated_output_tokens=row["estimated_output_tokens"],
        latency_ms=row["latency_ms"],
        official_question_snapshot_json=row["official_question_snapshot_json"],
        provider_used=row["provider_used"],
        model_used=row["model_used"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        deleted_at=row["deleted_at"],
        deleted_reason=row["deleted_reason"],
        course_name=row["course_name"],
        assignment_name=row["assignment_name"],
        question_title=row["question_title"],
        student_intent=intent,
        applied_level=row["applied_help_level_after_downgrade"],
        risk_level=risk_level,
    )


def _interaction_summary_columns():
    return (
        TutorInteraction.id,
        TutorInteraction.course_id,
        TutorInteraction.assignment_id,
        TutorInteraction.question_id,
        TutorInteraction.simulated_student_id,
        TutorInteraction.student_prompt,
        TutorInteraction.tutor_response,
        TutorInteraction.proposed_tutor_response,
        TutorInteraction.effective_help_level,
        TutorInteraction.applied_help_level_after_downgrade,
        TutorInteraction.downgraded,
        TutorInteraction.downgrade_reason,
        TutorInteraction.answer_seeking_count_current_request,
        TutorInteraction.answer_seeking_count_recent,
        TutorInteraction.intent_analysis_json,
        TutorInteraction.policy_decision_json,
        TutorInteraction.adaptive_response_decision_json,
        TutorInteraction.tutoring_stage,
        TutorInteraction.disclosure_limits_json,
        TutorInteraction.student_state,
        TutorInteraction.misconception_tags_json,
        TutorInteraction.struggle_drivers_json,
        TutorInteraction.unresolved,
        TutorInteraction.violation_prevented,
        TutorInteraction.violation_reason,
        TutorInteraction.voice_quality_json,
        TutorInteraction.repeated_response_detected,
        TutorInteraction.policy_jargon_detected,
        TutorInteraction.selected_provider,
        TutorInteraction.selected_model,
        TutorInteraction.reasoning_effort_used,
        TutorInteraction.max_output_tokens,
        TutorInteraction.llm_calls_used,
        TutorInteraction.skipped_llm,
        TutorInteraction.skip_reason,
        TutorInteraction.estimated_input_tokens,
        TutorInteraction.estimated_output_tokens,
        TutorInteraction.latency_ms,
        TutorInteraction.official_question_snapshot_json,
        TutorInteraction.provider_used,
        TutorInteraction.model_used,
        TutorInteraction.created_at,
        TutorInteraction.updated_at,
        TutorInteraction.deleted_at,
        TutorInteraction.deleted_reason,
        Course.title.label("course_name"),
        Assignment.title.label("assignment_name"),
        Question.title.label("question_title"),
    )


@router.get("/interactions", response_model=list[TutorInteractionSummary])
def list_interactions(
    db: DbSession,
    course_id: OptionalCourseIdQuery = None,
    assignment_id: OptionalAssignmentIdQuery = None,
    question_id: OptionalQuestionIdQuery = None,
    include_deleted: bool = Query(default=False),
    limit: int | None = Query(default=None, ge=1, le=100),
) -> list[TutorInteractionSummary]:
    stmt = (
        select(*_interaction_summary_columns())
        .join(Course, Course.id == TutorInteraction.course_id)
        .join(Assignment, Assignment.id == TutorInteraction.assignment_id)
        .join(Question, Question.id == TutorInteraction.question_id)
    )
    if course_id is not None:
        stmt = stmt.where(TutorInteraction.course_id == course_id)
    if assignment_id is not None:
        stmt = stmt.where(TutorInteraction.assignment_id == assignment_id)
    if question_id is not None:
        stmt = stmt.where(TutorInteraction.question_id == question_id)
    if not include_deleted:
        stmt = stmt.where(TutorInteraction.deleted_at.is_(None))
    if limit is not None:
        stmt = stmt.order_by(desc(TutorInteraction.created_at)).limit(limit)
    return [_interaction_summary(dict(row)) for row in db.execute(stmt).mappings().all()]


@router.get(
    "/questions/{question_id}/interactions", response_model=list[TutorInteractionRead]
)
def list_question_interactions(
    question_id: UUID,
    db: DbSession,
    include_deleted: bool = Query(default=False),
) -> list[TutorInteraction]:
    stmt = select(TutorInteraction).where(TutorInteraction.question_id == question_id)
    if not include_deleted:
        stmt = stmt.where(TutorInteraction.deleted_at.is_(None))
    return list(db.scalars(stmt).all())


@router.get(
    "/assignments/{assignment_id}/interactions", response_model=list[TutorInteractionRead]
)
def list_assignment_interactions(
    assignment_id: UUID,
    db: DbSession,
    include_deleted: bool = Query(default=False),
) -> list[TutorInteraction]:
    stmt = select(TutorInteraction).where(TutorInteraction.assignment_id == assignment_id)
    if not include_deleted:
        stmt = stmt.where(TutorInteraction.deleted_at.is_(None))
    return list(db.scalars(stmt).all())


@router.get("/interactions/{interaction_id}", response_model=TutorInteractionRead)
def get_interaction(
    interaction_id: UUID,
    db: DbSession,
    include_deleted: bool = Query(default=False),
) -> TutorInteraction:
    interaction = db.get(TutorInteraction, interaction_id)
    if interaction is None or (interaction.deleted_at is not None and not include_deleted):
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction
