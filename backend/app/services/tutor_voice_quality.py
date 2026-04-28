"""Deterministic tutor voice quality checks."""

from __future__ import annotations

import re
from collections.abc import Iterable

from pydantic import BaseModel, Field

from app.services.response_style import (
    detect_repeated_phrasing,
    rewrite_repetitive_boundary,
    select_human_process_phrase,
)

ROBOTIC_PHRASES = (
    "i am unable to",
    "i cannot provide academic assistance",
    "i cannot help with that request",
    "please provide your attempt",
)

POLICY_JARGON_PHRASES = (
    "at this setting",
    "at this help setting",
    "at this level",
    "according to policy",
    "configured by your professor",
    "your professor configured",
    "policy says",
    "according to the rules",
)


class VoiceQualityResult(BaseModel):
    robotic_phrasing_detected: bool = False
    repeated_boundary_detected: bool = False
    policy_jargon_detected: bool = False
    too_long: bool = False
    issues: list[str] = Field(default_factory=list)
    suggested_safe_rewrite: str | None = None


def check_tutor_voice_quality(
    response: str,
    conversation_history: Iterable[object],
    applied_help_level: int,
    *,
    student_prompt: str = "",
    tutoring_stage: str = "",
    student_state: str | None = None,
) -> VoiceQualityResult:
    normalized = _normalize(response)
    issues: list[str] = []
    robotic = _contains_any(normalized, ROBOTIC_PHRASES) or _good_effort_repeated(
        response, conversation_history
    )
    if robotic:
        issues.append("robotic_phrasing")
    policy_jargon = _contains_any(normalized, POLICY_JARGON_PHRASES)
    if policy_jargon:
        issues.append("policy_jargon")
    repeated = detect_repeated_phrasing(conversation_history, response)
    if repeated:
        issues.append("repeated_boundary")
    too_long = _too_long(response, applied_help_level)
    if too_long:
        issues.append("too_long")

    suggested = None
    if repeated:
        suggested = rewrite_repetitive_boundary(
            response,
            student_prompt,
            applied_help_level,
            tutoring_stage,
            student_state,
        )
    elif policy_jargon or robotic:
        suggested = select_human_process_phrase(
            student_state=student_state,
            applied_help_level=applied_help_level,
            tutoring_stage=tutoring_stage,
            prior_tutor_messages=_recent_tutor_messages(conversation_history),
            student_prompt=student_prompt,
        )

    return VoiceQualityResult(
        robotic_phrasing_detected=robotic,
        repeated_boundary_detected=repeated,
        policy_jargon_detected=policy_jargon,
        too_long=too_long,
        issues=issues,
        suggested_safe_rewrite=suggested if suggested and suggested != response else None,
    )


def _contains_any(normalized: str, phrases: Iterable[str]) -> bool:
    return any(_normalize(phrase) in normalized for phrase in phrases)


def _good_effort_repeated(response: str, conversation_history: Iterable[object]) -> bool:
    if "good effort" not in _normalize(response):
        return False
    return any(
        "good effort" in _normalize(message)
        for message in _recent_tutor_messages(conversation_history)
    )


def _recent_tutor_messages(conversation_history: Iterable[object]) -> list[str]:
    messages: list[str] = []
    for item in reversed(list(conversation_history)):
        role = getattr(item, "role", None)
        content = getattr(item, "content", None)
        if isinstance(item, dict):
            role = item.get("role", role)
            content = item.get("content", content)
        if role == "tutor" and content:
            messages.append(str(content))
        if len(messages) >= 3:
            break
    return messages


def _too_long(response: str, applied_help_level: int) -> bool:
    sentence_count = len([part for part in re.split(r"[.!?]+", response) if part.strip()])
    if applied_help_level <= 2:
        return sentence_count > 5 or len(response.split()) > 120
    if applied_help_level in {3, 4}:
        return sentence_count > 7 or len(response.split()) > 170
    return len(response.split()) > 320


def _normalize(text: str) -> str:
    text = re.sub(r"[^a-z0-9\s']", " ", str(text).lower())
    return " ".join(text.split())
