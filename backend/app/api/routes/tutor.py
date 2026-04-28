"""Tutor routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.db.models import Assignment, Question
from app.db.session import get_db
from app.schemas.tutor import TestAsStudentRequest, TestAsStudentResponse
from app.services.model_config import get_active_model_config
from app.services.tutor_orchestrator import TutorOrchestrator

router = APIRouter(tags=["tutor"])
DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


@router.post("/questions/{question_id}/test-as-student", response_model=TestAsStudentResponse)
async def test_as_student(
    question_id: UUID,
    payload: TestAsStudentRequest,
    db: DbSession,
    settings: AppSettings,
) -> TestAsStudentResponse:
    question = db.get(
        Question,
        question_id,
        options=(joinedload(Question.assignment).joinedload(Assignment.course),),
    )
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    config = get_active_model_config(db, settings)
    return await TutorOrchestrator(db, config).test_as_student(question, payload)
