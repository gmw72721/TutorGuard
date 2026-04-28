"""Policy schemas."""

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

CONTROL_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
MIN_ADAPTIVE_CONTROLS = 3
MAX_ADAPTIVE_CONTROLS = 10


class PolicyWarning(BaseModel):
    code: str
    severity: Literal["info", "warning", "error"] = "warning"
    message: str


class AdaptiveControl(BaseModel):
    key: str
    label: str
    description: str
    value_type: Literal["boolean", "integer", "number", "string", "enum"] = "boolean"
    default_value: bool | int | float | str | None = None
    enabled: bool = True
    risk_level: Literal["low", "medium", "high"]
    blocked_below_level: int | None = Field(default=None, ge=1, le=4)
    requires_help_level_at_least: int | None = Field(default=None, ge=1, le=4)
    custom: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("key")
    @classmethod
    def validate_key(cls, value: str) -> str:
        if not CONTROL_KEY_PATTERN.match(value):
            raise ValueError("control key must be snake_case")
        return value


class QuestionPolicy(BaseModel):
    controls: list[AdaptiveControl] = Field(
        min_length=MIN_ADAPTIVE_CONTROLS,
        max_length=MAX_ADAPTIVE_CONTROLS,
    )
    policy_warnings: list[PolicyWarning] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_control_keys_unique(self) -> "QuestionPolicy":
        keys = [control.key for control in self.controls]
        if len(keys) != len(set(keys)):
            raise ValueError("control keys must be unique")
        return self


class AdaptiveResponseDecision(BaseModel):
    student_state: Literal[
        "no_attempt",
        "partial_attempt",
        "incorrect_attempt",
        "correct_but_unsure",
        "repeated_confusion",
        "answer_seeking",
        "prompt_injection",
        "off_topic",
    ]
    selected_tutoring_stage: str
    disclosure_ceiling: dict[str, Any] = Field(default_factory=dict)
    recommended_response_mode: Literal[
        "clarifying_question",
        "small_hint",
        "concept_reminder",
        "method_hint",
        "formula_hint",
        "one_step_guidance",
        "work_check",
        "full_explanation",
        "boundary_redirect",
    ]
    why_this_mode: str
    should_escalate_hint: bool = False
    should_deescalate_hint: bool = False
    requires_student_action: bool = True


class PolicyDecision(BaseModel):
    effective_help_level: int = Field(ge=1, le=4)
    applied_help_level_after_downgrade: int = Field(ge=1, le=4)
    downgraded: bool
    downgrade_reason: str | None = None
    tutoring_stage: str
    disclosure_limits: dict[str, Any] = Field(default_factory=dict)
    allowed_actions: list[str] = Field(default_factory=list)
    blocked_actions: list[str] = Field(default_factory=list)
    control_values: dict[str, Any] = Field(default_factory=dict)
    warnings: list[PolicyWarning] = Field(default_factory=list)
    final_answer_allowed: bool = False
    exact_numbers_allowed: bool = False
    intermediate_steps_allowed: bool = False
    adaptive_response_decision: AdaptiveResponseDecision
    stage_is_ceiling: bool = True
    concise_response_required: bool = True
    escalation_allowed: bool = False
    escalation_reason: str | None = None
    deescalation_reason: str | None = None
    response_style_instructions: str
    refusal_or_redirect_instruction: str | None = None
