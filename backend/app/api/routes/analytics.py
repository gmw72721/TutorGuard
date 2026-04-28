"""Analytics routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.analytics import AnalyticsSummary
from app.services.analytics import AnalyticsService

router = APIRouter(tags=["analytics"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/courses/{course_id}/analytics/mock", response_model=AnalyticsSummary)
def course_mock_analytics(course_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).summary_for_course(course_id)


@router.get("/courses/{course_id}/analytics/summary", response_model=AnalyticsSummary)
def course_analytics_summary(course_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).get_course_analytics(course_id)


@router.get("/analytics/summary", response_model=AnalyticsSummary)
def analytics_summary(db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).summary_for_all()


@router.get("/assignments/{assignment_id}/analytics/mock", response_model=AnalyticsSummary)
def assignment_mock_analytics(assignment_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).summary_for_assignment(assignment_id)


@router.get("/assignments/{assignment_id}/analytics/summary", response_model=AnalyticsSummary)
def assignment_analytics_summary(assignment_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).summary_for_assignment(assignment_id)


@router.get("/questions/{question_id}/analytics/summary", response_model=AnalyticsSummary)
def question_analytics_summary(question_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).get_question_analytics(question_id)


@router.get("/courses/{course_id}/analytics/difficulty", response_model=AnalyticsSummary)
def course_analytics_difficulty(course_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).get_course_analytics(course_id)


@router.get("/courses/{course_id}/analytics/misconceptions", response_model=AnalyticsSummary)
def course_analytics_misconceptions(course_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).get_course_analytics(course_id)


@router.get("/courses/{course_id}/analytics/recommendations", response_model=AnalyticsSummary)
def course_analytics_recommendations(course_id: UUID, db: DbSession) -> AnalyticsSummary:
    return AnalyticsService(db).get_course_analytics(course_id)
