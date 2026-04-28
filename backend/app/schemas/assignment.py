"""Assignment schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AssignmentBase(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    default_help_level: int = Field(default=2, ge=1, le=4)
    due_at: datetime | None = None


class AssignmentCreate(AssignmentBase):
    pass


class AssignmentCreateWithCourse(AssignmentBase):
    course_id: UUID


class AssignmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    default_help_level: int | None = Field(default=None, ge=1, le=4)
    due_at: datetime | None = None


class AssignmentRead(AssignmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    deleted_reason: str | None = None


class AssignmentSummary(AssignmentRead):
    """Assignment response with UI-ready derived counts."""

    question_count: int = 0
    warning_count: int = 0
