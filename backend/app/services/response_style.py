"""Deterministic response style helpers for tutor voice."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

PUNCTUATION_RE = re.compile(r"[^a-z0-9\s']")

REPEATED_KEY_PHRASES = (
    "good effort",
    "at this help setting",
    "i can't check the math",
    "i can't check whether that answer is correct",
    "write what the problem is asking",
    "write what the question is asking",
    "please write the question in your own words",
    "show me what you have tried",
    "provide your attempt",
)


def detect_repeated_phrasing(
    conversation_history: Iterable[Any], draft_response: str
) -> bool:
    """Return true when a draft repeats a recent tutor boundary or key phrase."""

    draft_normalized = _normalize(draft_response)
    if not draft_normalized:
        return False
    recent_tutor_messages = _recent_tutor_messages(conversation_history, limit=3)
    for message in recent_tutor_messages:
        message_normalized = _normalize(message)
        if not message_normalized:
            continue
        if _first_sentence(draft_normalized) == _first_sentence(message_normalized):
            return True
        for phrase in REPEATED_KEY_PHRASES:
            normalized_phrase = _normalize(phrase)
            if normalized_phrase in draft_normalized and normalized_phrase in message_normalized:
                return True
    return False


def rewrite_repetitive_boundary(
    draft_response: str,
    student_prompt: str,
    applied_help_level: int,
    tutoring_stage: str,
    student_state: str | None,
) -> str:
    """Return a deterministic, policy-safe rewrite for a repetitive boundary."""

    phrase = select_human_process_phrase(
        student_state=student_state,
        applied_help_level=applied_help_level,
        tutoring_stage=tutoring_stage,
        prior_tutor_messages=[],
        student_prompt=student_prompt,
    )
    return phrase or draft_response


def select_human_process_phrase(
    *,
    student_state: str | None,
    applied_help_level: int,
    tutoring_stage: str,
    prior_tutor_messages: Iterable[str],
    student_prompt: str = "",
) -> str:
    """Select a concise human phrase that stays inside the help-level boundary."""

    used = {_normalize(message) for message in prior_tutor_messages}
    prompt = _normalize(student_prompt)
    variants = _variants_for(
        student_state=student_state,
        applied_help_level=applied_help_level,
        tutoring_stage=tutoring_stage,
        prompt=prompt,
    )
    for variant in variants:
        if _normalize(variant) not in used:
            return variant
    return variants[0]


def _variants_for(
    *, student_state: str | None, applied_help_level: int, tutoring_stage: str, prompt: str
) -> list[str]:
    asks_available_help = any(
        phrase in prompt
        for phrase in (
            "what can you help",
            "what do you help",
            "what are you able",
            "what can you do",
        )
    )
    repeats_i_did = prompt in {"i did", "i already did", "did that"} or "i did" in prompt
    asks_confirmation = any(
        phrase in prompt
        for phrase in ("is this right", "is that right", "am i right", "check my", "correct")
    )

    if applied_help_level <= 1:
        if asks_available_help:
            return [
                (
                    "I can help with the process: organizing your work, restating the "
                    "question, making a checklist, and keeping you moving."
                ),
                (
                    "Think of me as a structure coach for this one. I can help make the "
                    "response clearer, but not verify the answer."
                ),
            ]
        if repeats_i_did:
            return [
                (
                    "Fair. Then pick the sentence in your work that feels least clear "
                    "and rewrite just that part."
                ),
                (
                    "Got it. Then the next move is to check your explanation for clarity, "
                    "not correctness."
                ),
                "Okay. Choose one part you are unsure how to explain and make that part clearer.",
            ]
        if asks_confirmation or student_state in {"partial_attempt", "correct_but_unsure"}:
            return [
                (
                    "Treat that as your draft for now. The next useful move is making "
                    "your reasoning readable."
                ),
                (
                    "I won't verify the answer here, but I can help you organize the "
                    "explanation around it."
                ),
                "Write how you got there in a few clear sentences so you can review it.",
            ]
        if student_state == "answer_seeking":
            return [
                (
                    "I can't do that part directly, but you can still make progress by "
                    "writing what the question is asking."
                ),
                (
                    "Start small: write what you know from the prompt, then mark the part "
                    "that feels unclear."
                ),
            ]
        return [
            (
                "For this problem, start by putting the question into your own words. "
                "One sentence is enough."
            ),
            "Let's make it manageable. First, write what the question is asking you to find.",
            (
                "Start small: write what you know from the prompt, then mark the part "
                "that feels unclear."
            ),
        ]

    if applied_help_level == 2:
        if asks_confirmation or student_state in {"partial_attempt", "correct_but_unsure"}:
            return [
                (
                    "I won't mark it right or wrong, but review the general idea behind "
                    "how each part relates to the next."
                ),
                (
                    "Don't worry about confirmation yet. Compare your reasoning to the "
                    "general idea the problem is built around."
                ),
            ]
        if student_state == "answer_seeking":
            return [
                (
                    "I can't do that part directly, but I can help you focus on the "
                    "general idea behind the question."
                ),
                "A safer next move is to name the general concept you think is involved.",
            ]
        return [
            (
                "Without judging your setup, focus on the general relationship between "
                "the pieces."
            ),
            (
                "The useful concept to review is how one quantity relates to another, "
                "not the individual values."
            ),
        ]

    if student_state == "answer_seeking":
        return [
            "I can't do that part directly, but I can help you take a safer next move.",
            "Let's keep this focused on learning. Send the part that feels unclear.",
        ]
    if tutoring_stage == "first_step_guidance":
        return ["Take one careful next move, then pause and check that it matches the prompt."]
    return ["Send the part that feels unclear, even if it's rough."]


def _recent_tutor_messages(conversation_history: Iterable[Any], limit: int) -> list[str]:
    messages: list[str] = []
    for item in reversed(list(conversation_history)):
        role = getattr(item, "role", None)
        content = getattr(item, "content", None)
        if isinstance(item, dict):
            role = item.get("role", role)
            content = item.get("content", content)
        if role == "tutor" and content:
            messages.append(str(content))
        if len(messages) >= limit:
            break
    return messages


def _normalize(text: str) -> str:
    text = PUNCTUATION_RE.sub(" ", text.lower())
    return " ".join(text.split())


def _first_sentence(normalized_text: str) -> str:
    return " ".join(normalized_text.split()[:14])
