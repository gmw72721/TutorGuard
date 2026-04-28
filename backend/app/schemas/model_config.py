"""Model configuration schemas."""

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LLMProviderName(StrEnum):
    mock = "mock"
    openai = "openai"
    anthropic = "anthropic"
    gemini = "gemini"
    xai = "xai"


class ModelTask(StrEnum):
    tutor_response = "tutor_response"
    control_generator = "control_generator"


class ReasoningEffortName(StrEnum):
    none = "none"
    low = "low"
    medium = "medium"
    high = "high"


class ReasoningPolicy(BaseModel):
    level_1_effort: ReasoningEffortName = ReasoningEffortName.none
    level_2_effort: ReasoningEffortName = ReasoningEffortName.low
    level_3_effort: ReasoningEffortName = ReasoningEffortName.medium
    level_4_effort: ReasoningEffortName = ReasoningEffortName.high
    control_generation_effort: ReasoningEffortName = ReasoningEffortName.high

    level_1_max_output_tokens: int = Field(default=180, ge=1)
    level_2_max_output_tokens: int = Field(default=250, ge=1)
    level_3_max_output_tokens: int = Field(default=400, ge=1)
    level_4_max_output_tokens: int = Field(default=900, ge=1)
    control_generation_max_output_tokens: int = Field(default=1200, ge=1)

    skip_llm_for_obvious_answer_seeking: bool = True
    skip_llm_for_prompt_injection: bool = True
    max_llm_calls_per_student_turn: int = Field(default=1, ge=1)


class ModelConfigBase(BaseModel):
    tutor_response_provider: LLMProviderName = LLMProviderName.mock
    tutor_response_model: str = "mock-tutor"
    control_generator_provider: LLMProviderName = LLMProviderName.mock
    control_generator_model: str = "mock-control-generator"
    reasoning_policy: ReasoningPolicy = Field(default_factory=ReasoningPolicy)


class ModelConfigUpdate(ModelConfigBase):
    pass


class ModelConfigRead(ModelConfigBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    active: bool
    created_at: datetime
    updated_at: datetime


class ModelConfigTestTaskRequest(BaseModel):
    task: ModelTask
    prompt: str = "Smoke test"


class ModelConfigTestTaskResponse(BaseModel):
    task: ModelTask
    provider: LLMProviderName
    model: str
    ok: bool
    message: str
    error_code: str | None = None
    parsed_response: dict[str, Any] | None = None
    parsed_fields: list[str] = Field(default_factory=list)
