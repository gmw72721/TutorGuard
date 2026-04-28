"""Material schemas."""

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


class MaterialType(StrEnum):
    lecture_notes = "lecture_notes"
    homework = "homework"
    rubric = "rubric"
    solution = "solution"
    approved_example = "approved_example"
    professor_note = "professor_note"
    other = "other"


class VisibilityScope(StrEnum):
    professor_only = "professor_only"
    tutor_policy_only = "tutor_policy_only"
    student_help_allowed = "student_help_allowed"
    student_visible = "student_visible"


class ProfessorApprovalStatus(StrEnum):
    draft = "draft"
    approved = "approved"
    rejected = "rejected"


class StudentExposurePolicy(StrEnum):
    never_expose = "never_expose"
    summarize_only = "summarize_only"
    use_for_policy_but_do_not_quote = "use_for_policy_but_do_not_quote"
    can_quote_small_excerpts = "can_quote_small_excerpts"
    can_use_freely_within_help_level = "can_use_freely_within_help_level"


class MaterialUseMode(StrEnum):
    concept_background = "concept_background"
    strategy_hint = "strategy_hint"
    guided_step = "guided_step"
    full_teaching = "full_teaching"
    full_solution = "full_solution"
    answer_checking = "answer_checking"
    policy_reference = "policy_reference"
    misconception_detection = "misconception_detection"


class MaterialBase(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(min_length=1, max_length=255)
    material_type: MaterialType
    source_filename: str | None = Field(default=None, max_length=255)
    raw_text: str = Field(
        min_length=1,
        validation_alias=AliasChoices("raw_text", "content"),
    )
    visibility_scope: VisibilityScope | None = None
    allowed_help_levels_json: list[int] | None = None
    allowed_use_modes_json: list[MaterialUseMode] | None = None
    professor_approval_status: ProfessorApprovalStatus = ProfessorApprovalStatus.draft
    student_exposure_policy: StudentExposurePolicy | None = None
    retrieval_enabled: bool = False

    @model_validator(mode="after")
    def apply_material_policy_defaults(self) -> "MaterialBase":
        if self.material_type == MaterialType.solution:
            self.visibility_scope = self.visibility_scope or VisibilityScope.professor_only
            self.student_exposure_policy = (
                self.student_exposure_policy or StudentExposurePolicy.never_expose
            )
            self.allowed_help_levels_json = self.allowed_help_levels_json or []
            self.allowed_use_modes_json = self.allowed_use_modes_json or []
        elif self.material_type == MaterialType.rubric:
            self.visibility_scope = self.visibility_scope or VisibilityScope.tutor_policy_only
            self.student_exposure_policy = (
                self.student_exposure_policy
                or StudentExposurePolicy.use_for_policy_but_do_not_quote
            )
            self.allowed_help_levels_json = self.allowed_help_levels_json or []
            self.allowed_use_modes_json = self.allowed_use_modes_json or [
                MaterialUseMode.policy_reference
            ]
        elif self.material_type == MaterialType.lecture_notes:
            self.visibility_scope = self.visibility_scope or VisibilityScope.student_help_allowed
            self.student_exposure_policy = (
                self.student_exposure_policy or StudentExposurePolicy.can_quote_small_excerpts
            )
            self.allowed_help_levels_json = self.allowed_help_levels_json or [1, 2, 3, 4]
            self.allowed_use_modes_json = self.allowed_use_modes_json or [
                MaterialUseMode.concept_background,
                MaterialUseMode.strategy_hint,
                MaterialUseMode.guided_step,
                MaterialUseMode.full_teaching,
            ]
            if self.professor_approval_status == ProfessorApprovalStatus.approved:
                self.retrieval_enabled = self.retrieval_enabled or False
        elif self.material_type == MaterialType.approved_example:
            self.visibility_scope = self.visibility_scope or VisibilityScope.student_help_allowed
            self.student_exposure_policy = (
                self.student_exposure_policy or StudentExposurePolicy.summarize_only
            )
            self.allowed_help_levels_json = self.allowed_help_levels_json or [2, 3, 4]
            self.allowed_use_modes_json = self.allowed_use_modes_json or [
                MaterialUseMode.strategy_hint,
                MaterialUseMode.guided_step,
                MaterialUseMode.full_teaching,
            ]
        else:
            self.visibility_scope = self.visibility_scope or VisibilityScope.professor_only
            self.student_exposure_policy = (
                self.student_exposure_policy or StudentExposurePolicy.never_expose
            )
            self.allowed_help_levels_json = self.allowed_help_levels_json or []
            self.allowed_use_modes_json = self.allowed_use_modes_json or []
        return self

    @field_validator("allowed_help_levels_json")
    @classmethod
    def validate_allowed_help_levels(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return value
        invalid = [level for level in value if level < 1 or level > 4]
        if invalid:
            raise ValueError("allowed help levels must be between 1 and 4")
        return sorted(set(value))


class MaterialCreate(MaterialBase):
    pass


class MaterialCreateWithCourse(MaterialBase):
    course_id: UUID
    visibility_scope: VisibilityScope


class MaterialUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str | None = Field(default=None, min_length=1, max_length=255)
    material_type: MaterialType | None = None
    source_filename: str | None = Field(default=None, max_length=255)
    raw_text: str | None = Field(
        default=None,
        min_length=1,
        validation_alias=AliasChoices("raw_text", "content"),
    )
    visibility_scope: VisibilityScope | None = None
    allowed_help_levels_json: list[int] | None = None
    allowed_use_modes_json: list[MaterialUseMode] | None = None
    professor_approval_status: ProfessorApprovalStatus | None = None
    student_exposure_policy: StudentExposurePolicy | None = None
    retrieval_enabled: bool | None = None


class MaterialRead(MaterialBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID | None = None
    assignment_id: UUID | None = None
    question_id: UUID | None = None
    visibility_scope: VisibilityScope
    allowed_help_levels_json: list[int]
    allowed_use_modes_json: list[MaterialUseMode]
    student_exposure_policy: StudentExposurePolicy
    upload_status: str = "not_uploaded"
    processing_status: str = "not_started"
    file_size_bytes: int | None = None
    mime_type: str | None = None
    original_filename: str | None = None
    retrieval_last_synced_at: datetime | None = None
    retrieval_error: str | None = None
    openai_file_id: str | None = None
    openai_vector_store_id: str | None = None
    openai_vector_store_file_id: str | None = None
    openai_attributes_json: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    deleted_reason: str | None = None


class MaterialUploadResponse(MaterialRead):
    pass


class RetrievalStatusResponse(BaseModel):
    material_id: UUID
    retrieval_enabled: bool
    upload_status: str
    processing_status: str
    openai_file_id: str | None = None
    openai_vector_store_id: str | None = None
    openai_vector_store_file_id: str | None = None
    retrieval_last_synced_at: datetime | None = None
    retrieval_error: str | None = None


class FileSearchPreviewRequest(BaseModel):
    query: str = Field(min_length=1)
    max_results: int | None = Field(default=None, ge=1, le=20)
    include_results: bool = True
    material_types: list[MaterialType] | None = None
    use_modes: list[MaterialUseMode] = Field(
        default_factory=lambda: [MaterialUseMode.concept_background]
    )
    applied_help_level: int | None = Field(default=None, ge=1, le=4)


class FileSearchCitation(BaseModel):
    file_id: str | None = None
    filename: str | None = None
    material_id: UUID | None = None
    title: str | None = None
    snippet: str | None = None
    score: float | None = None


class BlockedMaterialReason(BaseModel):
    material_id: UUID
    title: str
    reason: str


class FileSearchPreviewResponse(BaseModel):
    question_id: UUID
    vector_store_ids: list[str] = Field(default_factory=list)
    allowed_material_ids: list[UUID] = Field(default_factory=list)
    blocked_materials: list[BlockedMaterialReason] = Field(default_factory=list)
    results: list[FileSearchCitation] = Field(default_factory=list)
