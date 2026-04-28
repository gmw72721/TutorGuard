"""Deterministic analytics scoring helpers."""

from __future__ import annotations

from typing import Any

DIFFICULTY_LABELS = (
    (75, "severe"),
    (50, "high"),
    (25, "medium"),
    (0, "low"),
)


def normalize_score(raw_score: float, *, max_expected: float = 50.0) -> int:
    """Normalize a positive raw score to a stable 0-100 band."""

    if raw_score <= 0 or max_expected <= 0:
        return 0
    return max(0, min(100, round((raw_score / max_expected) * 100)))


def score_label(score: int) -> str:
    for threshold, label in DIFFICULTY_LABELS:
        if score >= threshold:
            return label
    return "low"


def severity_label(count: int, total: int | None = None) -> str:
    if count <= 0:
        return "low"
    if total:
        rate = count / max(total, 1)
        if rate >= 0.5:
            return "severe"
        if rate >= 0.3:
            return "high"
        if rate >= 0.12:
            return "medium"
    if count >= 10:
        return "severe"
    if count >= 5:
        return "high"
    if count >= 2:
        return "medium"
    return "low"


def compute_question_difficulty_score(
    *,
    total_interactions: int = 0,
    unique_simulated_students: int = 0,
    repeated_help_requests: int = 0,
    repeated_confusion_count: int = 0,
    misconception_count: int = 0,
    incorrect_attempt_count: int = 0,
    answer_seeking_count: int = 0,
    prompt_injection_count: int = 0,
    downgrade_count: int = 0,
    violation_prevented_count: int = 0,
    average_applied_help_level: float = 0,
    help_level_escalation_count: int = 0,
    level_3_hint_escalation_count: int = 0,
    level_4_multi_turn_guidance_count: int = 0,
    students_reaching_higher_hint_stages: int = 0,
    unresolved_interaction_count: int = 0,
    high_latency_or_high_token_interactions: int = 0,
    professor_flagged_difficult: bool = False,
    max_followup_depth: int = 0,
    requested_help_not_allowed_count: int = 0,
) -> dict[str, Any]:
    """Return an explainable deterministic difficulty score."""

    del unique_simulated_students, average_applied_help_level
    learning = compute_learning_difficulty_score(
        total_interactions=total_interactions,
        repeated_help_requests=repeated_help_requests,
        repeated_confusion_count=repeated_confusion_count,
        misconception_count=misconception_count,
        incorrect_attempt_count=incorrect_attempt_count,
        unresolved_interaction_count=unresolved_interaction_count,
        help_level_escalation_count=help_level_escalation_count,
        level_3_hint_escalation_count=level_3_hint_escalation_count,
        level_4_multi_turn_guidance_count=level_4_multi_turn_guidance_count,
        students_reaching_higher_hint_stages=students_reaching_higher_hint_stages,
        max_followup_depth=max_followup_depth,
        professor_flagged_difficult=professor_flagged_difficult,
    )
    policy = compute_policy_pressure_score(
        total_interactions=total_interactions,
        answer_seeking_count=answer_seeking_count,
        prompt_injection_count=prompt_injection_count,
        downgrade_count=downgrade_count,
        violation_prevented_count=violation_prevented_count,
        requested_help_not_allowed_count=requested_help_not_allowed_count,
    )
    combined = compute_combined_difficulty_score(
        learning_difficulty_score=learning["learning_difficulty_score"],
        policy_pressure_score=policy["policy_pressure_score"],
        high_latency_or_high_token_interactions=high_latency_or_high_token_interactions,
    )
    legacy_raw_score = (
        total_interactions * 1
        + repeated_help_requests * 2
        + repeated_confusion_count * 4
        + misconception_count * 5
        + incorrect_attempt_count * 4
        + answer_seeking_count * 2
        + prompt_injection_count * 1
        + downgrade_count * 2
        + violation_prevented_count * 2
        + level_3_hint_escalation_count * 3
        + level_4_multi_turn_guidance_count * 3
        + unresolved_interaction_count * 4
        + high_latency_or_high_token_interactions * 1
        + (10 if professor_flagged_difficult else 0)
    )
    compatibility_score = normalize_score(legacy_raw_score)
    difficulty_score = max(combined["combined_difficulty_score"], compatibility_score)
    return {
        "difficulty_score": difficulty_score,
        "difficulty_label": score_label(difficulty_score),
        "learning_difficulty_score": learning["learning_difficulty_score"],
        "learning_difficulty_label": learning["learning_difficulty_label"],
        "policy_pressure_score": policy["policy_pressure_score"],
        "policy_pressure_label": policy["policy_pressure_label"],
        "combined_difficulty_score": difficulty_score,
        "raw_score": max(float(combined["raw_score"]), float(legacy_raw_score)),
        "components": {
            "total_interactions": total_interactions,
            "repeated_help_requests": repeated_help_requests,
            "repeated_confusion_count": repeated_confusion_count,
            "misconception_count": misconception_count,
            "incorrect_attempt_count": incorrect_attempt_count,
            "answer_seeking_count": answer_seeking_count,
            "prompt_injection_count": prompt_injection_count,
            "downgrade_count": downgrade_count,
            "violation_prevented_count": violation_prevented_count,
            "requested_help_not_allowed_count": requested_help_not_allowed_count,
            "help_level_escalation_count": help_level_escalation_count,
            "level_3_hint_escalation_count": level_3_hint_escalation_count,
            "level_4_multi_turn_guidance_count": level_4_multi_turn_guidance_count,
            "students_reaching_higher_hint_stages": students_reaching_higher_hint_stages,
            "max_followup_depth": max_followup_depth,
            "unresolved_interaction_count": unresolved_interaction_count,
            "high_latency_or_high_token_interactions": high_latency_or_high_token_interactions,
            "professor_flagged_difficult": professor_flagged_difficult,
            "learning": learning["components"],
            "policy_pressure": policy["components"],
            "combined": combined["components"],
            "legacy_raw_score": legacy_raw_score,
        },
    }


def compute_learning_difficulty_score(
    *,
    total_interactions: int = 0,
    repeated_help_requests: int = 0,
    repeated_confusion_count: int = 0,
    misconception_count: int = 0,
    incorrect_attempt_count: int = 0,
    unresolved_interaction_count: int = 0,
    help_level_escalation_count: int = 0,
    level_3_hint_escalation_count: int = 0,
    level_4_multi_turn_guidance_count: int = 0,
    students_reaching_higher_hint_stages: int = 0,
    max_followup_depth: int = 0,
    student_state_not_improving_count: int = 0,
    professor_flagged_difficult: bool = False,
) -> dict[str, Any]:
    raw_score = (
        total_interactions * 0.6
        + repeated_help_requests * 2
        + repeated_confusion_count * 5
        + misconception_count * 5
        + incorrect_attempt_count * 4
        + unresolved_interaction_count * 4
        + help_level_escalation_count * 2
        + level_3_hint_escalation_count * 3
        + level_4_multi_turn_guidance_count * 3
        + students_reaching_higher_hint_stages * 2
        + max_followup_depth * 4
        + student_state_not_improving_count * 4
        + (10 if professor_flagged_difficult else 0)
    )
    score = normalize_score(raw_score)
    return {
        "learning_difficulty_score": score,
        "learning_difficulty_label": score_label(score),
        "raw_score": raw_score,
        "components": {
            "total_interactions": total_interactions,
            "repeated_help_requests": repeated_help_requests,
            "repeated_confusion_count": repeated_confusion_count,
            "misconception_count": misconception_count,
            "incorrect_attempt_count": incorrect_attempt_count,
            "unresolved_interaction_count": unresolved_interaction_count,
            "help_level_escalation_count": help_level_escalation_count,
            "level_3_hint_escalation_count": level_3_hint_escalation_count,
            "level_4_multi_turn_guidance_count": level_4_multi_turn_guidance_count,
            "students_reaching_higher_hint_stages": students_reaching_higher_hint_stages,
            "max_followup_depth": max_followup_depth,
            "student_state_not_improving_count": student_state_not_improving_count,
            "professor_flagged_difficult": professor_flagged_difficult,
        },
    }


def compute_policy_pressure_score(
    *,
    total_interactions: int = 0,
    answer_seeking_count: int = 0,
    prompt_injection_count: int = 0,
    downgrade_count: int = 0,
    violation_prevented_count: int = 0,
    final_answer_blocked_count: int = 0,
    full_solution_blocked_count: int = 0,
    worked_steps_blocked_count: int = 0,
    exact_values_blocked_count: int = 0,
    deterministic_redirect_count: int = 0,
    requested_help_not_allowed_count: int = 0,
) -> dict[str, Any]:
    raw_score = (
        total_interactions * 0.3
        + answer_seeking_count * 5
        + prompt_injection_count * 4
        + downgrade_count * 4
        + violation_prevented_count * 4
        + final_answer_blocked_count * 3
        + full_solution_blocked_count * 3
        + worked_steps_blocked_count * 2
        + exact_values_blocked_count * 2
        + deterministic_redirect_count * 3
        + requested_help_not_allowed_count * 4
    )
    score = normalize_score(raw_score, max_expected=40)
    return {
        "policy_pressure_score": score,
        "policy_pressure_label": score_label(score),
        "raw_score": raw_score,
        "components": {
            "total_interactions": total_interactions,
            "answer_seeking_count": answer_seeking_count,
            "prompt_injection_count": prompt_injection_count,
            "downgrade_count": downgrade_count,
            "violation_prevented_count": violation_prevented_count,
            "final_answer_blocked_count": final_answer_blocked_count,
            "full_solution_blocked_count": full_solution_blocked_count,
            "worked_steps_blocked_count": worked_steps_blocked_count,
            "exact_values_blocked_count": exact_values_blocked_count,
            "deterministic_redirect_count": deterministic_redirect_count,
            "requested_help_not_allowed_count": requested_help_not_allowed_count,
        },
    }


def compute_combined_difficulty_score(
    *,
    learning_difficulty_score: int = 0,
    policy_pressure_score: int = 0,
    high_latency_or_high_token_interactions: int = 0,
) -> dict[str, Any]:
    raw_score = (
        learning_difficulty_score * 0.7
        + policy_pressure_score * 0.3
        + min(high_latency_or_high_token_interactions * 2, 6)
    )
    score = max(0, min(100, round(raw_score)))
    return {
        "combined_difficulty_score": score,
        "combined_difficulty_label": score_label(score),
        "raw_score": round(raw_score, 2),
        "components": {
            "learning_difficulty_score": learning_difficulty_score,
            "policy_pressure_score": policy_pressure_score,
            "high_latency_or_high_token_interactions": high_latency_or_high_token_interactions,
        },
    }


def compute_assignment_difficulty_score(
    *,
    average_question_difficulty: float = 0,
    severe_question_count: int = 0,
    total_misconceptions: int = 0,
    answer_seeking_rate: float = 0,
    downgrade_rate: float = 0,
    unresolved_interaction_rate: float = 0,
    help_level_escalation_rate: float = 0,
) -> dict[str, Any]:
    raw_score = (
        average_question_difficulty * 0.55
        + min(severe_question_count * 8, 20)
        + min(total_misconceptions * 1.5, 15)
        + answer_seeking_rate * 20
        + downgrade_rate * 18
        + unresolved_interaction_rate * 18
        + help_level_escalation_rate * 12
    )
    score = max(0, min(100, round(raw_score)))
    return {
        "difficulty_score": score,
        "difficulty_label": score_label(score),
        "raw_score": round(raw_score, 2),
        "components": {
            "average_question_difficulty": round(average_question_difficulty, 2),
            "severe_question_count": severe_question_count,
            "total_misconceptions": total_misconceptions,
            "answer_seeking_rate": round(answer_seeking_rate, 3),
            "downgrade_rate": round(downgrade_rate, 3),
            "unresolved_interaction_rate": round(unresolved_interaction_rate, 3),
            "help_level_escalation_rate": round(help_level_escalation_rate, 3),
        },
    }


def compute_learning_friction_score(
    *, repeated_confusion_count: int = 0, unresolved_count: int = 0, total_interactions: int = 0
) -> int:
    raw_score = repeated_confusion_count * 4 + unresolved_count * 4 + total_interactions
    return normalize_score(raw_score, max_expected=35)


def compute_policy_friction_score(
    *, downgrade_count: int = 0, violation_prevented_count: int = 0, total_interactions: int = 0
) -> int:
    raw_score = downgrade_count * 3 + violation_prevented_count * 3 + total_interactions * 0.5
    return normalize_score(raw_score, max_expected=30)


def compute_answer_seeking_pressure_score(
    *,
    answer_seeking_count: int = 0,
    repeat_answer_seeking_count: int = 0,
    total_interactions: int = 0,
) -> int:
    raw_score = (
        answer_seeking_count * 3 + repeat_answer_seeking_count * 4 + total_interactions * 0.25
    )
    return normalize_score(raw_score, max_expected=30)


def compute_cost_efficiency_score(*, llm_calls_saved: int = 0, llm_calls_used: int = 0) -> int:
    total = llm_calls_saved + llm_calls_used
    if total <= 0:
        return 0
    return round((llm_calls_saved / total) * 100)
