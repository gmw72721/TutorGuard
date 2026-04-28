"""Course schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class CourseBase(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(min_length=1, max_length=255)
    course_code: str | None = Field(default=None, max_length=50)
    description: str | None = None
    term_label: str | None = Field(
        default=None,
        max_length=100,
        validation_alias=AliasChoices("term_label", "term"),
    )


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str | None = Field(default=None, min_length=1, max_length=255)
    course_code: str | None = Field(default=None, max_length=50)
    description: str | None = None
    term_label: str | None = Field(
        default=None,
        max_length=100,
        validation_alias=AliasChoices("term_label", "term"),
    )


class CourseRead(CourseBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    deleted_reason: str | None = None


class CourseSummary(CourseRead):
    """Course response used by the admin UI dashboard and course index.

    These count fields are derived from non-deleted child records so the
    frontend does not need to invent assignment/question/warning totals.
    """

    assignment_count: int = 0
    question_count: int = 0
    warning_count: int = 0
