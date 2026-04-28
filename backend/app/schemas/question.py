"""Question schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class QuestionBase(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1)
    help_level_override: int | None = Field(default=None, ge=1, le=4)
    professor_notes: str | None = None


class QuestionCreate(QuestionBase):
    pass


class QuestionCreateWithAssignment(QuestionBase):
    assignment_id: UUID


class QuestionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    body: str | None = Field(default=None, min_length=1)
    help_level_override: int | None = Field(
        default=None,
        ge=1,
        le=4,
        validation_alias=AliasChoices("help_level_override", "override_help_level"),
    )
    professor_notes: str | None = None
    control_policy_json: dict[str, Any] | None = None
    policy_warnings_json: list[dict[str, Any]] | None = None
    detected_question_type: str | None = None
    detected_question_type_confidence: float | None = Field(default=None, ge=0, le=1)
    detected_skills_json: list[str] | None = None
    likely_course_topics_json: list[str] | None = None


class QuestionControlGenerationRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    body: str | None = Field(default=None, min_length=1)


class QuestionRead(QuestionBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assignment_id: UUID
    detected_question_type: str | None = None
    detected_question_type_confidence: float | None = None
    detected_skills_json: list[str] | None = None
    likely_course_topics_json: list[str] | None = None
    control_policy_json: dict[str, Any] = Field(default_factory=dict)
    policy_warnings_json: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    deleted_reason: str | None = None
