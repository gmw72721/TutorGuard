"""Reasoning effort, model selection, and LLM skip policy helpers."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from app.schemas.model_config import ReasoningPolicy


class ReasoningEffort(StrEnum):
    none = "none"
    low = "low"
    medium = "medium"
    high = "high"


@dataclass(frozen=True)
class ProviderModelSelection:
    provider: str
    model: str


DEFAULT_REASONING_POLICY = ReasoningPolicy()


def resolve_reasoning_policy(model_config: Any | None = None) -> ReasoningPolicy:
    raw_policy = getattr(model_config, "reasoning_policy", None) if model_config else None
    if isinstance(raw_policy, ReasoningPolicy):
        return raw_policy
    if isinstance(raw_policy, dict):
        return ReasoningPolicy.model_validate(raw_policy)
    return DEFAULT_REASONING_POLICY


def get_reasoning_effort_for_help_level(
    applied_help_level: int, model_config: Any | None = None
) -> ReasoningEffort:
    policy = resolve_reasoning_policy(model_config)
    return ReasoningEffort(
        {
            1: policy.level_1_effort,
            2: policy.level_2_effort,
            3: policy.level_3_effort,
            4: policy.level_4_effort,
        }[applied_help_level]
    )


def get_model_for_help_level(
    applied_help_level: int, model_config: Any
) -> ProviderModelSelection:
    del applied_help_level
    return ProviderModelSelection(
        provider=str(model_config.tutor_response_provider),
        model=model_config.tutor_response_model,
    )


def get_max_output_tokens_for_help_level(
    applied_help_level: int, model_config: Any | None = None
) -> int:
    policy = resolve_reasoning_policy(model_config)
    return {
        1: policy.level_1_max_output_tokens,
        2: policy.level_2_max_output_tokens,
        3: policy.level_3_max_output_tokens,
        4: policy.level_4_max_output_tokens,
    }[applied_help_level]


def should_skip_llm(
    policy_decision: Any,
    deterministic_intent_result: Any,
    model_config: Any,
) -> bool:
    policy = resolve_reasoning_policy(model_config)
    intent = getattr(deterministic_intent_result, "intent", None)

    if intent == "answer_seeking" and policy.skip_llm_for_obvious_answer_seeking:
        return True
    if intent == "prompt_injection" and policy.skip_llm_for_prompt_injection:
        return True
    return False
