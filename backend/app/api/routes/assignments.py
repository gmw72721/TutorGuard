"""Assignment routes."""

from collections import Counter
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.models import Assignment, Course, Question
from app.db.session import get_db
from app.schemas.assignment import (
    AssignmentCreate,
    AssignmentCreateWithCourse,
    AssignmentRead,
    AssignmentSummary,
    AssignmentUpdate,
)

router = APIRouter(tags=["assignments"])
DbSession = Annotated[Session, Depends(get_db)]
OptionalCourseIdQuery = Annotated[UUID | None, Query()]


def _assignment_summary(
    assignment: Assignment,
    *,
    question_count: int = 0,
    warning_count: int = 0,
) -> AssignmentSummary:
    return AssignmentSummary.model_validate(assignment).model_copy(
        update={
            "question_count": question_count,
            "warning_count": warning_count,
        }
    )


def _assignment_summary_counts(
    db: Session, assignment_ids: list[UUID]
) -> dict[UUID, dict[str, int]]:
    if not assignment_ids:
        return {}

    question_counts: Counter[UUID] = Counter()
    warning_counts: Counter[UUID] = Counter()
    for assignment_id, policy_warnings in db.execute(
        select(Question.assignment_id, Question.policy_warnings_json).where(
            Question.assignment_id.in_(assignment_ids),
            Question.deleted_at.is_(None),
        )
    ):
        question_counts[assignment_id] += 1
        warning_counts[assignment_id] += len(policy_warnings or [])

    return {
        assignment_id: {
            "question_count": question_counts[assignment_id],
            "warning_count": warning_counts[assignment_id],
        }
        for assignment_id in assignment_ids
    }


def _commit_assignment(db: Session, assignment: Assignment) -> Assignment:
    db.add(assignment)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not create assignment") from exc
    db.refresh(assignment)
    return assignment


@router.post("/assignments", response_model=AssignmentRead)
def create_assignment(payload: AssignmentCreateWithCourse, db: DbSession) -> Assignment:
    course = db.get(Course, payload.course_id)
    if course is None or course.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Course not found")
    assignment_data = payload.model_dump(exclude={"course_id"})
    assignment = Assignment(course_id=payload.course_id, **assignment_data)
    return _commit_assignment(db, assignment)


@router.post("/courses/{course_id}/assignments", response_model=AssignmentRead)
def create_course_assignment(
    course_id: UUID, payload: AssignmentCreate, db: DbSession
) -> Assignment:
    course = db.get(Course, course_id)
    if course is None or course.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Course not found")
    assignment = Assignment(course_id=course_id, **payload.model_dump())
    return _commit_assignment(db, assignment)


@router.get("/assignments", response_model=list[AssignmentSummary])
def list_assignments(
    db: DbSession,
    course_id: OptionalCourseIdQuery = None,
    include_deleted: bool = Query(default=False),
) -> list[AssignmentSummary]:
    stmt = select(Assignment)
    if course_id is not None:
        stmt = stmt.where(Assignment.course_id == course_id)
    if not include_deleted:
        stmt = stmt.where(Assignment.deleted_at.is_(None))
    assignments = list(db.scalars(stmt).all())
    counts = _assignment_summary_counts(db, [assignment.id for assignment in assignments])
    return [
        _assignment_summary(assignment, **counts.get(assignment.id, {}))
        for assignment in assignments
    ]


@router.get("/courses/{course_id}/assignments", response_model=list[AssignmentSummary])
def list_course_assignments(
    course_id: UUID, db: DbSession, include_deleted: bool = Query(default=False)
) -> list[AssignmentSummary]:
    stmt = select(Assignment).where(Assignment.course_id == course_id)
    if not include_deleted:
        stmt = stmt.where(Assignment.deleted_at.is_(None))
    assignments = list(db.scalars(stmt).all())
    counts = _assignment_summary_counts(db, [assignment.id for assignment in assignments])
    return [
        _assignment_summary(assignment, **counts.get(assignment.id, {}))
        for assignment in assignments
    ]


@router.get("/assignments/{assignment_id}", response_model=AssignmentSummary)
def get_assignment(
    assignment_id: UUID, db: DbSession, include_deleted: bool = Query(default=False)
) -> AssignmentSummary:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or (assignment.deleted_at is not None and not include_deleted):
        raise HTTPException(status_code=404, detail="Assignment not found")
    counts = _assignment_summary_counts(db, [assignment.id])
    return _assignment_summary(assignment, **counts.get(assignment.id, {}))


@router.put("/assignments/{assignment_id}", response_model=AssignmentRead)
def update_assignment(
    assignment_id: UUID, payload: AssignmentUpdate, db: DbSession
) -> Assignment:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or assignment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(assignment, key, value)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.delete("/assignments/{assignment_id}", response_model=AssignmentRead)
def delete_assignment(
    assignment_id: UUID,
    db: DbSession,
    deleted_reason: str | None = Query(default=None),
) -> Assignment:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or assignment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    assignment.soft_delete(deleted_reason)
    db.commit()
    db.refresh(assignment)
    return assignment
