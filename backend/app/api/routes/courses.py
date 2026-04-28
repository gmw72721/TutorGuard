"""Course routes."""

from collections import Counter
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.models import Assignment, Course, Question
from app.db.session import get_db
from app.schemas.course import CourseCreate, CourseRead, CourseSummary, CourseUpdate

router = APIRouter(prefix="/courses", tags=["courses"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=CourseRead)
def create_course(payload: CourseCreate, db: DbSession) -> Course:
    course = Course(**payload.model_dump())
    db.add(course)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not create course") from exc
    db.refresh(course)
    return course


def _course_summary(
    course: Course,
    *,
    assignment_count: int = 0,
    question_count: int = 0,
    warning_count: int = 0,
) -> CourseSummary:
    return CourseSummary.model_validate(course).model_copy(
        update={
            "assignment_count": assignment_count,
            "question_count": question_count,
            "warning_count": warning_count,
        }
    )


def _course_summary_counts(db: Session, course_ids: list[UUID]) -> dict[UUID, dict[str, int]]:
    if not course_ids:
        return {}

    assignment_counts: Counter[UUID] = Counter()
    assignment_to_course: dict[UUID, UUID] = {}
    for assignment_id, course_id in db.execute(
        select(Assignment.id, Assignment.course_id).where(
            Assignment.course_id.in_(course_ids),
            Assignment.deleted_at.is_(None),
        )
    ):
        assignment_to_course[assignment_id] = course_id
        assignment_counts[course_id] += 1

    question_counts: Counter[UUID] = Counter()
    warning_counts: Counter[UUID] = Counter()
    if assignment_to_course:
        for assignment_id, policy_warnings in db.execute(
            select(Question.assignment_id, Question.policy_warnings_json).where(
                Question.assignment_id.in_(assignment_to_course.keys()),
                Question.deleted_at.is_(None),
            )
        ):
            course_id = assignment_to_course[assignment_id]
            question_counts[course_id] += 1
            warning_counts[course_id] += len(policy_warnings or [])

    return {
        course_id: {
            "assignment_count": assignment_counts[course_id],
            "question_count": question_counts[course_id],
            "warning_count": warning_counts[course_id],
        }
        for course_id in course_ids
    }


@router.get("", response_model=list[CourseSummary])
def list_courses(
    db: DbSession, include_deleted: bool = Query(default=False)
) -> list[CourseSummary]:
    stmt = select(Course)
    if not include_deleted:
        stmt = stmt.where(Course.deleted_at.is_(None))
    courses = list(db.scalars(stmt).all())
    counts = _course_summary_counts(db, [course.id for course in courses])
    return [_course_summary(course, **counts.get(course.id, {})) for course in courses]


@router.get("/{course_id}", response_model=CourseSummary)
def get_course(
    course_id: UUID, db: DbSession, include_deleted: bool = Query(default=False)
) -> CourseSummary:
    course = db.get(Course, course_id)
    if course is None or (course.deleted_at is not None and not include_deleted):
        raise HTTPException(status_code=404, detail="Course not found")
    counts = _course_summary_counts(db, [course.id])
    return _course_summary(course, **counts.get(course.id, {}))


@router.put("/{course_id}", response_model=CourseRead)
def update_course(course_id: UUID, payload: CourseUpdate, db: DbSession) -> Course:
    course = db.get(Course, course_id)
    if course is None or course.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Course not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(course, key, value)
    db.commit()
    db.refresh(course)
    return course


@router.delete("/{course_id}", response_model=CourseRead)
def delete_course(
    course_id: UUID,
    db: DbSession,
    deleted_reason: str | None = Query(default=None),
) -> Course:
    course = db.get(Course, course_id)
    if course is None or course.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Course not found")
    course.soft_delete(deleted_reason)
    db.commit()
    db.refresh(course)
    return course
