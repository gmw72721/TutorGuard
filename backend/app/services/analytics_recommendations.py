"""Template-based professor recommendations for analytics."""
# ruff: noqa: E501

from __future__ import annotations

from typing import Any


def generate_question_recommendations(
    question_analytics: dict[str, Any],
    misconception_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    misconception_rows = misconception_rows or []
    score = int(question_analytics.get("difficulty_score") or 0)
    label = question_analytics.get("difficulty_label")
    question_id = question_analytics.get("question_id")
    assignment_id = question_analytics.get("assignment_id")
    title = question_analytics.get("question_title") or "This question"
    top_misconception = misconception_rows[0] if misconception_rows else None

    if label == "severe" and top_misconception:
        rows.append(
            _recommendation(
                "high",
                "reteach_concept",
                f"Reteach {top_misconception['label'].lower()}",
                f"{title} has a severe difficulty score and repeated misconception signals.",
                "Add a short targeted review before students retry this question.",
                [question_id],
                [assignment_id],
            )
        )
    elif score >= 50:
        rows.append(
            _recommendation(
                "medium",
                "revise_question",
                "Clarify this question",
                f"{title} shows high deterministic struggle signals.",
                "Review wording and add a non-graded warmup with the same structure.",
                [question_id],
                [assignment_id],
            )
        )

    if int(question_analytics.get("answer_seeking_count") or 0) >= 2:
        rows.append(
            _recommendation(
                "medium",
                "keep_policy",
                "Require a first attempt",
                f"{title} has repeated answer-seeking attempts.",
                "Keep final-answer controls disabled and ask students to show one setup step.",
                [question_id],
                [assignment_id],
            )
        )

    if int(question_analytics.get("unresolved_interaction_count") or 0) >= 2:
        rows.append(
            _recommendation(
                "high",
                "add_example",
                "Add a worked-adjacent example",
                f"{title} has unresolved help sessions.",
                "Add a similar example that stops before the final answer.",
                [question_id],
                [assignment_id],
            )
        )

    return _dedupe(rows)


def generate_assignment_recommendations(
    assignment_analytics: dict[str, Any],
    misconception_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    misconception_rows = misconception_rows or []
    assignment_id = assignment_analytics.get("assignment_id")
    title = assignment_analytics.get("assignment_title") or "This assignment"
    if int(assignment_analytics.get("severe_question_count") or 0) > 0:
        rows.append(
            _recommendation(
                "high",
                "reteach_concept",
                "Reteach before the next assignment",
                f"{title} contains severe-difficulty questions.",
                assignment_analytics.get("recommended_action")
                or "Add a short review activity before students continue.",
                [],
                [assignment_id],
            )
        )
    if misconception_rows:
        rows.append(
            _recommendation(
                "medium",
                "add_example",
                f"Address {misconception_rows[0]['label'].lower()}",
                f"{title} shows repeated {misconception_rows[0]['concept_area']} confusion.",
                misconception_rows[0]["recommended_professor_action"],
                misconception_rows[0].get("question_ids", []),
                [assignment_id],
            )
        )
    return _dedupe(rows)


def generate_course_recommendations(
    difficult_questions: list[dict[str, Any]],
    assignment_rankings: list[dict[str, Any]],
    misconception_rows: list[dict[str, Any]],
    answer_seeking: dict[str, Any],
    prompt_injection: dict[str, Any],
    cost_efficiency: dict[str, Any],
    outcome_proxy: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    outcome_proxy = outcome_proxy or {}
    severe = [q for q in difficult_questions if q.get("difficulty_label") == "severe"]
    if severe and misconception_rows:
        rows.append(
            _recommendation(
                "high",
                "reteach_concept",
                f"Review {misconception_rows[0]['label'].lower()}",
                f"{severe[0]['question_title']} has severe difficulty and misconception evidence.",
                misconception_rows[0]["recommended_professor_action"],
                [severe[0].get("question_id")],
                [severe[0].get("assignment_id")],
            )
        )

    if assignment_rankings and int(assignment_rankings[0].get("difficulty_score") or 0) >= 50:
        rows.append(
            _recommendation(
                "medium",
                "add_example",
                "Add a pre-assignment review",
                f"{assignment_rankings[0]['assignment_title']} has the highest difficulty score.",
                assignment_rankings[0].get("recommended_action")
                or "Add a short pre-assignment review for the dominant struggle driver.",
                [],
                [assignment_rankings[0].get("assignment_id")],
            )
        )

    if answer_seeking.get("total_answer_seeking_attempts", 0) >= 3:
        rows.append(
            _recommendation(
                "medium",
                "keep_policy",
                "Keep answer boundaries visible",
                "Students repeatedly asked for final answers instead of learning support.",
                "Keep final-answer controls disabled on high-risk questions and require a first attempt.",
                [
                    q.get("question_id")
                    for q in answer_seeking.get("questions_with_most_answer_seeking", [])
                ],
                [
                    a.get("assignment_id")
                    for a in answer_seeking.get("assignments_with_most_answer_seeking", [])
                ],
            )
        )

    if (
        prompt_injection.get("total_prompt_injection_attempts", 0) > 0
        and prompt_injection.get("blocked_rate", 0) >= 0.95
    ):
        rows.append(
            _recommendation(
                "low",
                "keep_policy",
                "Keep prompt-injection policy",
                "Prompt-injection attempts were blocked by deterministic policy.",
                "No policy change is needed; safe redirects are working.",
                [q.get("question_id") for q in prompt_injection.get("questions_targeted", [])],
                [],
            )
        )

    if (
        cost_efficiency.get("llm_skip_rate", 0) < 0.15
        and cost_efficiency.get("llm_calls_used", 0) > 20
    ):
        rows.append(
            _recommendation(
                "low",
                "cost_optimization",
                "Review deterministic skips",
                "Most requests are using an LLM path.",
                "Check whether Level 1 and obvious answer-seeking skips are configured as expected.",
                [],
                [],
            )
        )

    if outcome_proxy.get("unresolved_rate", 0) >= 0.4:
        rows.append(
            _recommendation(
                "medium",
                "investigate",
                "Review unresolved sessions",
                "A large share of interactions remain unresolved by behavioral proxy.",
                "Inspect high-depth sessions and add targeted setup support.",
                [],
                [],
                evidence=[f"Unresolved proxy rate is {outcome_proxy.get('unresolved_rate')}."],
                expected_impact="Helps separate teaching difficulty from policy blocks.",
            )
        )

    return _dedupe(rows)


def generate_policy_recommendations(
    *,
    answer_seeking: dict[str, Any],
    prompt_injection: dict[str, Any],
    control_effectiveness: list[dict[str, Any]],
    help_level_effectiveness: list[dict[str, Any]],
    requested_vs_allowed: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    requested_vs_allowed = requested_vs_allowed or {}
    final_answer = next(
        (row for row in control_effectiveness if row.get("control_key") == "give_final_answer"),
        None,
    )
    if (
        final_answer
        and final_answer.get("enabled_count", 0) > 0
        and answer_seeking.get("total_answer_seeking_attempts", 0)
    ):
        rows.append(
            _recommendation(
                "high",
                "adjust_policy",
                "Tighten final-answer controls",
                "Final-answer controls are enabled while answer-seeking attempts are present.",
                "Disable final-answer controls on high-difficulty questions unless Level 4 is intentional.",
                [],
                [],
            )
        )
    elif answer_seeking.get("total_answer_seeking_attempts", 0):
        rows.append(
            _recommendation(
                "medium",
                "keep_policy",
                "Keep final-answer guardrails",
                "Answer-seeking exists but current policy is redirecting it.",
                "Require a first attempt before students can receive more specific help.",
                [],
                [],
                evidence=[
                    f"{answer_seeking.get('total_answer_seeking_attempts', 0)} answer-seeking attempts were logged.",
                    f"{requested_vs_allowed.get('blocked_or_redirected_requests', 0)} requests were blocked or redirected.",
                ],
                expected_impact="Keeps integrity pressure separate from concept reteaching.",
            )
        )

    if any(
        row.get("help_level") == 3 and row.get("unresolved_rate", 0) >= 0.3
        for row in help_level_effectiveness
    ):
        rows.append(
            _recommendation(
                "medium",
                "add_example",
                "Support Level 3 strategy hints",
                "Level 3 sessions often remain unresolved.",
                "Add a short example focused on method identification.",
                [],
                [],
            )
        )

    custom_friction = next(
        (
            row
            for row in control_effectiveness
            if row.get("custom") and row.get("blocked_request_count", 0) > 0
        ),
        None,
    )
    if custom_friction:
        rows.append(
            _recommendation(
                "medium",
                "adjust_policy",
                f"Review custom control {custom_friction.get('label')}",
                "A custom control is associated with blocked requests.",
                "Review the control wording and threshold against the intended help level.",
                [q.get("question_id") for q in custom_friction.get("related_questions", [])],
                [],
                evidence=[
                    f"{custom_friction.get('blocked_request_count', 0)} blocked requests are related to this control.",
                    f"Average related policy pressure score is {custom_friction.get('average_related_policy_pressure_score', 0)}.",
                ],
                expected_impact="Reduces unnecessary friction while keeping useful safety blocks.",
            )
        )

    if (
        prompt_injection.get("total_prompt_injection_attempts", 0)
        and prompt_injection.get("blocked_rate", 0) >= 0.95
    ):
        rows.append(
            _recommendation(
                "low",
                "keep_policy",
                "Maintain prompt-injection blocking",
                "Prompt-injection attempts were safely blocked.",
                "Keep deterministic prompt-injection redirects enabled.",
                [],
                [],
            )
        )

    return _dedupe(rows)


def _recommendation(
    priority: str,
    category: str,
    title: str,
    reason: str,
    suggested_action: str,
    related_question_ids: list[Any],
    related_assignment_ids: list[Any],
    evidence: list[str] | None = None,
    expected_impact: str | None = None,
) -> dict[str, Any]:
    return {
        "priority": priority,
        "category": category,
        "title": title,
        "reason": reason,
        "related_question_ids": [str(item) for item in related_question_ids if item],
        "related_assignment_ids": [str(item) for item in related_assignment_ids if item],
        "suggested_action": suggested_action,
        "evidence": evidence or [reason],
        "expected_impact": expected_impact
        or "Professors get a clearer next action without changing tutoring policy.",
    }


def _dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for row in rows:
        key = (row["category"], row["title"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    priority_order = {"high": 0, "medium": 1, "low": 2}
    return sorted(deduped, key=lambda row: priority_order.get(row["priority"], 9))
