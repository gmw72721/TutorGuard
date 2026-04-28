"""Question routes."""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.db.models import Assignment, Question
from app.db.session import get_db
from app.schemas.policy import QuestionPolicy
from app.schemas.question import (
    QuestionControlGenerationRequest,
    QuestionCreate,
    QuestionCreateWithAssignment,
    QuestionRead,
    QuestionUpdate,
)
from app.services.control_generator import AdaptiveControlGenerator, AdaptiveControlGeneratorResult
from app.services.llm.factory import get_llm_provider
from app.services.model_config import get_active_model_config
from app.services.policy_engine import compute_effective_help_level
from app.services.reasoning_policy import resolve_reasoning_policy

router = APIRouter(tags=["questions"])
DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]
logger = logging.getLogger(__name__)


def _request_scoped_session_factory(db: Session) -> sessionmaker[Session]:
    return sessionmaker(
        bind=db.get_bind(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def _commit_question(db: Session, question: Question) -> Question:
    db.add(question)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not create question") from exc
    db.refresh(question)
    return question


def _effective_help_level_for_question(question: Question, db: Session) -> int:
    assignment = question.assignment or db.get(Assignment, question.assignment_id)
    if assignment is None:
        return question.help_level_override or 3
    return compute_effective_help_level(
        assignment.default_help_level,
        question.help_level_override,
    )


async def _generate_controls_for_question(
    question: Question,
    db: Session,
    settings: Settings,
) -> AdaptiveControlGeneratorResult:
    result = await _generate_controls_for_text(
        question.title,
        question.body,
        effective_help_level=_effective_help_level_for_question(question, db),
        db=db,
        settings=settings,
    )
    _store_generated_controls(question, result, db)
    return result


async def _generate_controls_for_text(
    title: str,
    body: str,
    *,
    effective_help_level: int,
    db: Session,
    settings: Settings,
) -> AdaptiveControlGeneratorResult:
    config = get_active_model_config(db, settings)
    provider = get_llm_provider(config.control_generator_provider)
    generator = AdaptiveControlGenerator(
        provider=provider,
        model=config.control_generator_model,
        reasoning_effort=resolve_reasoning_policy(config).control_generation_effort,
    )
    return await generator.generate_for_question(
        title,
        body,
        effective_help_level=effective_help_level,
    )


def _store_generated_controls(
    question: Question,
    result: AdaptiveControlGeneratorResult,
    db: Session,
) -> None:
    question.detected_question_type = result.detected_question_type
    question.detected_question_type_confidence = result.confidence
    question.detected_skills_json = result.detected_skills
    question.likely_course_topics_json = result.likely_course_topics
    question.control_policy_json = {
        "controls": [control.model_dump() for control in result.controls]
    }
    question.policy_warnings_json = [warning.model_dump() for warning in result.policy_warnings]
    db.commit()
    db.refresh(question)


async def _generate_controls_background(
    question_id: UUID,
    settings: Settings,
    session_factory: sessionmaker[Session],
) -> None:
    db = session_factory()
    try:
        question = db.get(Question, question_id)
        if question is None or question.deleted_at is not None:
            return
        await _generate_controls_for_question(question, db, settings)
    except Exception:
        db.rollback()
        logger.exception("Failed to generate adaptive controls for question %s", question_id)
    finally:
        db.close()


def _schedule_control_generation(
    background_tasks: BackgroundTasks,
    question_id: UUID,
    db: Session,
    settings: Settings,
) -> None:
    background_tasks.add_task(
        _generate_controls_background,
        question_id,
        settings,
        _request_scoped_session_factory(db),
    )


def _create_question_record(
    assignment_id: UUID,
    payload: QuestionCreate,
    db: Session,
) -> Question:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or assignment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    question = Question(
        assignment_id=assignment_id,
        control_policy_json={},
        policy_warnings_json=[],
        **payload.model_dump(),
    )
    return _commit_question(db, question)


@router.post("/questions", response_model=QuestionRead)
def create_question(
    payload: QuestionCreateWithAssignment,
    db: DbSession,
    settings: AppSettings,
    background_tasks: BackgroundTasks,
) -> Question:
    question_payload = QuestionCreate.model_validate(
        payload.model_dump(exclude={"assignment_id"})
    )
    question = _create_question_record(payload.assignment_id, question_payload, db)
    _schedule_control_generation(background_tasks, question.id, db, settings)
    return question


@router.post("/assignments/{assignment_id}/questions", response_model=QuestionRead)
def create_assignment_question(
    assignment_id: UUID, payload: QuestionCreate, db: DbSession
) -> Question:
    return _create_question_record(assignment_id, payload, db)


@router.get("/assignments/{assignment_id}/questions", response_model=list[QuestionRead])
def list_assignment_questions(
    assignment_id: UUID, db: DbSession, include_deleted: bool = Query(default=False)
) -> list[Question]:
    stmt = select(Question).where(Question.assignment_id == assignment_id)
    if not include_deleted:
        stmt = stmt.where(Question.deleted_at.is_(None))
    return list(db.scalars(stmt).all())


@router.get("/questions/{question_id}", response_model=QuestionRead)
def get_question(
    question_id: UUID, db: DbSession, include_deleted: bool = Query(default=False)
) -> Question:
    question = db.get(Question, question_id)
    if question is None or (question.deleted_at is not None and not include_deleted):
        raise HTTPException(status_code=404, detail="Question not found")
    return question


@router.put("/questions/{question_id}", response_model=QuestionRead)
def update_question(question_id: UUID, payload: QuestionUpdate, db: DbSession) -> Question:
    question = db.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        if key == "control_policy_json" and value is None:
            value = {}
        if key == "policy_warnings_json" and value is None:
            value = []
        setattr(question, key, value)
    db.commit()
    db.refresh(question)
    return question


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(
    question_id: UUID,
    db: DbSession,
    deleted_reason: str | None = Query(default=None),
) -> None:
    question = db.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    question.soft_delete(deleted_reason)
    db.commit()
    return None


@router.post(
    "/questions/{question_id}/generate-controls",
    response_model=AdaptiveControlGeneratorResult,
)
async def generate_question_controls(
    question_id: UUID,
    db: DbSession,
    settings: AppSettings,
    payload: QuestionControlGenerationRequest | None = None,
    persist: bool = Query(default=True),
) -> AdaptiveControlGeneratorResult:
    question = db.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")

    if persist and (payload is None or (payload.title is None and payload.body is None)):
        return await _generate_controls_for_question(question, db, settings)

    result = await _generate_controls_for_text(
        payload.title if payload and payload.title is not None else question.title,
        payload.body if payload and payload.body is not None else question.body,
        effective_help_level=_effective_help_level_for_question(question, db),
        db=db,
        settings=settings,
    )
    if persist:
        _store_generated_controls(question, result, db)
    return result


@router.get("/questions/{question_id}/policy", response_model=QuestionPolicy)
def get_question_policy(question_id: UUID, db: DbSession) -> QuestionPolicy:
    question = db.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    return QuestionPolicy.model_validate(question.control_policy_json)


@router.put("/questions/{question_id}/policy", response_model=QuestionPolicy)
def put_question_policy(
    question_id: UUID, payload: QuestionPolicy, db: DbSession
) -> QuestionPolicy:
    question = db.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    question.control_policy_json = payload.model_dump()
    question.policy_warnings_json = [warning.model_dump() for warning in payload.policy_warnings]
    db.commit()
    return payload


@router.post("/questions/{question_id}/validate-policy", response_model=QuestionPolicy)
def validate_question_policy_route(
    question_id: UUID, payload: QuestionPolicy, db: DbSession
) -> QuestionPolicy:
    question = db.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    return payload
