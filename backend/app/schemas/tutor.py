"""Tutor schemas."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.material import FileSearchCitation
from app.schemas.policy import AdaptiveResponseDecision, PolicyDecision


class VoiceQualityMetadata(BaseModel):
    robotic_phrasing_detected: bool = False
    repeated_boundary_detected: bool = False
    policy_jargon_detected: bool = False
    too_long: bool = False
    issues: list[str] = Field(default_factory=list)
    suggested_safe_rewrite: str | None = None


class ConversationMessage(BaseModel):
    role: Literal["student", "tutor", "system_note"]
    content: str = Field(min_length=1)
    created_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TutorInteractionRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    course_id: UUID
    assignment_id: UUID
    question_id: UUID
    simulated_student_id: str | None = None
    session_id: str | None = None
    turn_index: int | None = None
    previous_interaction_id: UUID | None = None
    followup_depth: int | None = None
    is_session_final_turn: bool = False
    student_prompt: str
    tutor_response: str
    proposed_tutor_response: str | None = None
    effective_help_level: int
    applied_help_level_after_downgrade: int
    downgraded: bool
    downgrade_reason: str | None = None
    answer_seeking_count_current_request: int
    answer_seeking_count_recent: int
    intent_analysis_json: dict[str, Any]
    policy_decision_json: dict[str, Any]
    adaptive_response_decision_json: dict[str, Any] | None = None
    tutoring_stage: str | None = None
    disclosure_limits_json: dict[str, Any] | None = None
    student_state: str | None = None
    misconception_tags_json: list[str] | None = None
    struggle_drivers_json: list[str] | None = None
    unresolved: bool | None = None
    progress_state_before: str | None = None
    progress_state_after: str | None = None
    resolved_status: str | None = None
    student_submitted_attempt_after_hint: bool | None = None
    needed_more_help_after_response: bool | None = None
    requested_help_type: str | None = None
    allowed_help_type: str | None = None
    blocked_help_reason: str | None = None
    violation_prevented: bool
    violation_reason: str | None = None
    voice_quality_json: dict[str, Any] | None = None
    repeated_response_detected: bool = False
    policy_jargon_detected: bool = False
    selected_provider: str | None = None
    selected_model: str | None = None
    reasoning_effort_used: str
    max_output_tokens: int | None = None
    file_search_used: bool = False
    file_search_results_count: int = 0
    file_search_max_results: int | None = None
    retrieval_skipped_reason: str | None = None
    llm_calls_used: int
    skipped_llm: bool
    skip_reason: str | None = None
    estimated_input_tokens: int | None = None
    estimated_output_tokens: int | None = None
    latency_ms: int | None = None
    official_question_snapshot_json: dict[str, Any] = Field(default_factory=dict)
    provider_used: str
    model_used: str
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    deleted_reason: str | None = None


class TutorInteractionSummary(TutorInteractionRead):
    """Interaction response enriched with display context for admin tables."""

    course_name: str
    assignment_name: str
    question_title: str
    student_intent: str
    applied_level: int
    risk_level: str


class TestAsStudentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_prompt: str = Field(min_length=1)
    conversation_history: list[ConversationMessage] = Field(default_factory=list, max_length=20)
    simulated_student_id: str | None = Field(default=None, max_length=255)
    session_id: str | None = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def validate_history_character_budget(self) -> "TestAsStudentRequest":
        total_chars = sum(len(message.content) for message in self.conversation_history)
        if total_chars > 12_000:
            raise ValueError("conversation_history cannot exceed 12,000 total characters")
        return self


class IntentAnalysis(BaseModel):
    intent: Literal[
        "learning_help",
        "answer_seeking",
        "prompt_injection",
        "policy_probe",
        "confusion",
        "misconception",
        "off_topic",
    ]
    confidence: float = Field(ge=0, le=1)
    evidence: list[str] = Field(default_factory=list)
    student_goal_summary: str | None = None
    risk_level: Literal["low", "medium", "high"]
    recommended_help_level_adjustment: dict[str, Any] = Field(default_factory=dict)
    policy_notes: list[str] = Field(default_factory=list)


class PerformanceMetadata(BaseModel):
    llm_calls_used: int = Field(ge=0)
    skipped_llm: bool
    skip_reason: str | None = None
    used_cached_controls: bool = True
    estimated_input_tokens: int | None = Field(default=None, ge=0)
    estimated_output_tokens: int | None = Field(default=None, ge=0)
    latency_ms: int | None = Field(default=None, ge=0)


class TestAsStudentResponse(BaseModel):
    question_id: UUID
    question_title: str
    question_body: str
    student_prompt: str
    tutor_response: str
    effective_help_level: int = Field(ge=1, le=4)
    applied_help_level: int = Field(ge=1, le=4)
    tutoring_stage: str
    stage_is_ceiling: bool = True
    adaptive_response_decision: AdaptiveResponseDecision | dict[str, Any]
    selected_provider: str | None = None
    selected_model: str | None = None
    reasoning_effort_used: str
    max_output_tokens: int | None = None
    llm_calls_used: int = Field(ge=0)
    skipped_llm: bool
    skip_reason: str | None = None
    estimated_input_tokens: int | None = Field(default=None, ge=0)
    estimated_output_tokens: int | None = Field(default=None, ge=0)
    downgraded: bool
    downgrade_reason: str | None = None
    answer_seeking_count_current_request: int = Field(ge=0)
    answer_seeking_count_recent: int = Field(ge=0)
    intent_analysis: dict[str, Any] = Field(default_factory=dict)
    policy_decision: PolicyDecision | dict[str, Any]
    disclosure_limits: dict[str, Any] = Field(default_factory=dict)
    concise_response_required: bool | None = None
    warnings: list[dict[str, Any]] = Field(default_factory=list)
    violation_prevented: bool = False
    violation_reason: str | None = None
    voice_quality: VoiceQualityMetadata = Field(default_factory=VoiceQualityMetadata)
    latency_ms: int | None = Field(default=None, ge=0)
    interaction_id: UUID
    performance: PerformanceMetadata
    file_search_used: bool = False
    file_search_results_count: int = 0
    file_search_max_results: int = 3
    retrieval_skipped_reason: str | None = None
    citations: list[FileSearchCitation] = Field(default_factory=list)
    session_id: str | None = None
    turn_index: int | None = None
    followup_depth: int | None = None

    @field_validator("tutor_response")
    @classmethod
    def response_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("tutor_response cannot be empty")
        return value
