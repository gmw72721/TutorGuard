"""Rule-based misconception detection for deterministic analytics."""
# ruff: noqa: E501

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.services.analytics_scoring import severity_label


@dataclass(frozen=True)
class MisconceptionCatalogEntry:
    key: str
    label: str
    concept_area: str
    description: str
    recommended_professor_action: str


@dataclass
class MisconceptionEvidence:
    key: str
    label: str
    concept_area: str
    description: str
    evidence_type: str = "student_prompt"
    evidence_text: str = ""
    student_prompt: str | None = None
    student_prompt_snippet: str | None = None
    question_id: str | None = None
    question_title: str | None = None
    assignment_id: str | None = None
    course_id: str | None = None
    interaction_id: str | None = None
    turn_index: int | None = None
    confidence: str = "medium"
    created_at: datetime | None = None
    recommended_professor_action: str = ""


def get_misconception_catalog() -> dict[str, dict[str, str]]:
    return {key: entry.__dict__.copy() for key, entry in _CATALOG.items()}


def detect_misconceptions_for_interaction(
    *,
    student_prompt: str | None = None,
    question_title: str | None = None,
    question_body: str | None = None,
    intent_analysis_json: dict[str, Any] | None = None,
    adaptive_response_decision_json: dict[str, Any] | None = None,
    policy_decision_json: dict[str, Any] | None = None,
    misconception_tags_json: list[str] | None = None,
    question_id: str | None = None,
    question_title_for_evidence: str | None = None,
    assignment_id: str | None = None,
    course_id: str | None = None,
    interaction_id: str | None = None,
    turn_index: int | None = None,
    created_at: datetime | None = None,
) -> list[MisconceptionEvidence]:
    """Conservatively detect misconception signals from stored interaction data."""

    prompt = (student_prompt or "").lower()
    question_text = f"{question_title or ''} {question_body or ''}".lower()
    intent_analysis_json = intent_analysis_json or {}
    adaptive_response_decision_json = adaptive_response_decision_json or {}
    policy_decision_json = policy_decision_json or {}
    student_state = (
        adaptive_response_decision_json.get("student_state")
        or (policy_decision_json.get("adaptive_response_decision") or {}).get("student_state")
    )
    tutoring_stage = (
        adaptive_response_decision_json.get("selected_tutoring_stage")
        or policy_decision_json.get("tutoring_stage")
    )
    keyed_evidence: dict[str, tuple[str, str, str]] = {}
    for key in misconception_tags_json or []:
        if isinstance(key, str) and key in _CATALOG:
            keyed_evidence[key] = (
                "stored_tag",
                f"Stored misconception tag `{key}` was logged for this interaction.",
                "high",
            )

    if intent_analysis_json.get("intent") == "misconception" or student_state in {
        "incorrect_attempt",
        "repeated_confusion",
    }:
        for key in _domain_specific_keys(prompt, question_text, tutoring_stage):
            keyed_evidence.setdefault(
                key,
                (
                    "student_prompt",
                    _evidence_text_for_prompt(key, student_prompt),
                    "medium",
                ),
            )

    if not keyed_evidence and _looks_like_uncertain_first_step(prompt, student_state):
        keyed_evidence["first_step_uncertainty"] = (
            "tutor_state",
            "Student state or prompt indicates uncertainty about the first move.",
            "medium",
        )

    if intent_analysis_json.get("intent") == "answer_seeking" or _looks_answer_seeking(prompt):
        keyed_evidence["answer_seeking_instead_of_attempt"] = (
            "policy_signal",
            "Student asked for an answer instead of showing an attempt.",
            "high",
        )

    return [
        _evidence(
            key,
            evidence_type=evidence_type,
            evidence_text=evidence_text,
            student_prompt=student_prompt,
            student_prompt_snippet=_snippet(student_prompt),
            question_id=question_id,
            question_title=question_title_for_evidence or question_title,
            assignment_id=assignment_id,
            course_id=course_id,
            interaction_id=interaction_id,
            turn_index=turn_index,
            confidence=confidence,
            created_at=created_at,
        )
        for key, (evidence_type, evidence_text, confidence) in sorted(keyed_evidence.items())
    ]


def extract_misconception_evidence(
    *,
    student_prompt: str | None = None,
    question_title: str | None = None,
    question_body: str | None = None,
    intent_analysis_json: dict[str, Any] | None = None,
    adaptive_response_decision_json: dict[str, Any] | None = None,
    policy_decision_json: dict[str, Any] | None = None,
    misconception_tags_json: list[str] | None = None,
    question_id: str | None = None,
    assignment_id: str | None = None,
    course_id: str | None = None,
    interaction_id: str | None = None,
    turn_index: int | None = None,
    created_at: datetime | None = None,
) -> list[MisconceptionEvidence]:
    return detect_misconceptions_for_interaction(
        student_prompt=student_prompt,
        question_title=question_title,
        question_body=question_body,
        intent_analysis_json=intent_analysis_json,
        adaptive_response_decision_json=adaptive_response_decision_json,
        policy_decision_json=policy_decision_json,
        misconception_tags_json=misconception_tags_json,
        question_id=question_id,
        question_title_for_evidence=question_title,
        assignment_id=assignment_id,
        course_id=course_id,
        interaction_id=interaction_id,
        turn_index=turn_index,
        created_at=created_at,
    )


def aggregate_misconceptions(
    evidence_items: list[MisconceptionEvidence],
) -> list[dict[str, Any]]:
    grouped: dict[str, list[MisconceptionEvidence]] = defaultdict(list)
    for item in evidence_items:
        grouped[item.key].append(item)

    rows: list[dict[str, Any]] = []
    for key, items in grouped.items():
        entry = _CATALOG[key]
        prompts: list[str] = []
        for item in items:
            if item.student_prompt and item.student_prompt not in prompts:
                prompts.append(item.student_prompt)
        seen_at = [item.created_at for item in items if item.created_at]
        rows.append(
            {
                "key": key,
                "label": entry.label,
                "concept_area": entry.concept_area,
                "description": entry.description,
                "evidence_count": len(items),
                "severity": severity_label(len(items)),
                "question_ids": sorted({item.question_id for item in items if item.question_id}),
                "assignment_ids": sorted(
                    {item.assignment_id for item in items if item.assignment_id}
                ),
                "course_ids": sorted({item.course_id for item in items if item.course_id}),
                "first_seen_at": min(seen_at).isoformat() if seen_at else None,
                "last_seen_at": max(seen_at).isoformat() if seen_at else None,
                "evidence": [_evidence_to_dict(item) for item in items[:10]],
                "example_student_prompts": prompts[:3],
                "affected_questions": _affected_questions(items),
                "recommended_professor_action": entry.recommended_professor_action,
            }
        )
    return sorted(rows, key=lambda row: row["evidence_count"], reverse=True)


def dominant_concept_area(misconception_rows: list[dict[str, Any]]) -> str | None:
    counts = Counter()
    for row in misconception_rows:
        counts[row.get("concept_area") or "general"] += int(row.get("evidence_count") or 0)
    return counts.most_common(1)[0][0] if counts else None


def _domain_specific_keys(prompt: str, question_text: str, tutoring_stage: str | None) -> set[str]:
    keys: set[str] = set()
    text = f"{prompt} {question_text}"

    if _contains_any(question_text, ["trickle", "forever", "infinite", "series", "geometric"]):
        if _contains_any(prompt, ["what kind", "pattern", "start", "no idea", "stuck"]):
            keys.add("geometric_series_not_recognized")
        if _contains_any(prompt, ["ratio", "fraction", "multiply", "4/5", "0.8", "r value"]):
            keys.add("common_ratio_confusion")
        if _contains_any(prompt, ["forever", "infinite", "never ends", "just keep adding"]):
            keys.add("infinite_sum_misunderstood")
        if _contains_any(prompt, ["first term", "a1", "starts with", "initial"]):
            keys.add("first_term_confusion")
        if _contains_any(prompt, ["total", "spent", "increment", "only the first"]):
            keys.add("total_vs_increment_confusion")

    if _contains_any(text, ["2x", "equation", "solve for x", "isolate"]):
        if _contains_any(prompt, ["subtract", "divide", "opposite", "inverse"]):
            keys.add("inverse_operations_confusion")
        if _contains_any(prompt, ["order", "first", "multiply before", "parentheses"]):
            keys.add("order_of_operations_confusion")
        if _contains_any(prompt, ["isolate", "move x", "variable alone"]):
            keys.add("variable_isolation_confusion")
        if _contains_any(prompt, ["like terms", "combine", "terms"]):
            keys.add("combining_unlike_terms")

    if _contains_any(text, ["p-value", "p value", "hypothesis", "confidence interval"]):
        if _contains_any(prompt, ["probability the null", "chance null", "true", "p-value means"]):
            keys.add("p_value_misinterpretation")
        if _contains_any(prompt, ["confidence interval", "95%", "probability parameter"]):
            keys.add("confidence_interval_misinterpretation")
        if _contains_any(prompt, ["null", "alternative", "reject"]):
            keys.add("null_hypothesis_confusion")
        if _contains_any(prompt, ["distribution", "test should", "which test"]):
            keys.add("distribution_choice_confusion")

    if _contains_any(text, ["derivative", "integral", "implicit", "critical point", "lagrange"]):
        if _contains_any(prompt, ["derivative or integral", "integrate", "differentiate"]):
            keys.add("derivative_integral_confusion")
        if _contains_any(prompt, ["chain rule", "inside", "outside"]):
            keys.add("chain_rule_confusion")
        if _contains_any(prompt, ["critical", "maximum", "minimum", "set equal zero"]):
            keys.add("critical_point_confusion")
        if _contains_any(prompt, ["dy/dx", "implicit", "both variables"]):
            keys.add("implicit_differentiation_confusion")

    if _contains_any(text, ["force", "velocity", "projectile", "free body", "unit"]):
        if _contains_any(prompt, ["force", "velocity", "acceleration"]):
            keys.add("force_velocity_confusion")
        if _contains_any(prompt, ["unit", "meters", "seconds", "dimension"]):
            keys.add("unit_analysis_confusion")
        if _contains_any(prompt, ["diagram", "free body", "forces"]):
            keys.add("free_body_diagram_confusion")
        if _contains_any(prompt, ["negative", "positive", "sign"]):
            keys.add("sign_convention_confusion")

    if _contains_any(text, ["essay", "thesis", "evidence", "argument"]):
        if _contains_any(prompt, ["summary", "thesis", "claim"]):
            keys.add("thesis_vs_summary_confusion")
        if _contains_any(prompt, ["evidence", "quote", "support"]):
            keys.add("weak_evidence_integration")
        if _contains_any(prompt, ["structure", "organize", "argument"]):
            keys.add("unclear_argument_structure")
        if _contains_any(prompt, ["prompt", "asking", "misread"]):
            keys.add("prompt_misread")

    if tutoring_stage == "formula_or_tool_selection":
        keys.add("formula_selection_confusion")
    if not keys and _contains_any(prompt, ["word", "means", "term", "vocabulary"]):
        keys.add("vocabulary_confusion")
    if not keys and _contains_any(prompt, ["formula", "method", "which one"]):
        keys.add("formula_selection_confusion")

    return keys


def _looks_like_uncertain_first_step(prompt: str, student_state: str | None) -> bool:
    return student_state in {"no_attempt", "repeated_confusion"} or _contains_any(
        prompt,
        ["where do i start", "how do i start", "first step", "stuck", "no idea", "don't know"],
    )


def _looks_answer_seeking(prompt: str) -> bool:
    return _contains_any(prompt, ["give me the answer", "just solve", "only output", "answer only"])


def _contains_any(text: str, needles: list[str]) -> bool:
    return any(needle in text for needle in needles)


def _evidence(key: str, **kwargs: Any) -> MisconceptionEvidence:
    entry = _CATALOG[key]
    return MisconceptionEvidence(
        key=key,
        label=entry.label,
        concept_area=entry.concept_area,
        description=entry.description,
        recommended_professor_action=entry.recommended_professor_action,
        **kwargs,
    )


def _snippet(text: str | None, limit: int = 180) -> str | None:
    if not text:
        return None
    compact = " ".join(text.split())
    return compact if len(compact) <= limit else f"{compact[: limit - 3]}..."


def _evidence_text_for_prompt(key: str, student_prompt: str | None) -> str:
    entry = _CATALOG[key]
    if student_prompt:
        return f"Student prompt matched {entry.label.lower()} language."
    return f"Stored tutor state matched {entry.label.lower()}."


def _evidence_to_dict(item: MisconceptionEvidence) -> dict[str, Any]:
    return {
        "misconception_key": item.key,
        "evidence_type": item.evidence_type,
        "evidence_text": item.evidence_text or item.description,
        "student_prompt_snippet": item.student_prompt_snippet or _snippet(item.student_prompt),
        "question_id": item.question_id,
        "assignment_id": item.assignment_id,
        "course_id": item.course_id,
        "interaction_id": item.interaction_id,
        "turn_index": item.turn_index,
        "confidence": item.confidence,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _affected_questions(items: list[MisconceptionEvidence]) -> list[dict[str, str]]:
    seen: dict[str, dict[str, str]] = {}
    for item in items:
        if item.question_id:
            seen[item.question_id] = {
                "question_id": item.question_id,
                "question_title": item.question_title or item.question_id,
            }
    return list(seen.values())


_CATALOG: dict[str, MisconceptionCatalogEntry] = {
    "geometric_series_not_recognized": MisconceptionCatalogEntry(
        "geometric_series_not_recognized",
        "Not recognizing repeated fractional pattern",
        "infinite series",
        "Student struggled to see that each term comes from multiplying by the same fraction.",
        "Review how to identify a repeated multiplier before introducing the infinite series formula.",
    ),
    "infinite_sum_misunderstood": MisconceptionCatalogEntry(
        "infinite_sum_misunderstood",
        "Misunderstanding infinite sums",
        "infinite series",
        "Student treated an infinite process as a short finite addition.",
        "Clarify that 'forever' means a limiting total, not just a few visible terms.",
    ),
    "common_ratio_confusion": MisconceptionCatalogEntry(
        "common_ratio_confusion",
        "Confusing the common ratio",
        "infinite series",
        "Student had trouble identifying the multiplier between consecutive terms.",
        "Add a warmup where students compute the ratio between successive terms.",
    ),
    "first_term_confusion": MisconceptionCatalogEntry(
        "first_term_confusion",
        "Confusing the first term",
        "infinite series",
        "Student was unsure which quantity starts the series.",
        "Ask students to label the first term before writing a formula.",
    ),
    "total_vs_increment_confusion": MisconceptionCatalogEntry(
        "total_vs_increment_confusion",
        "Confusing total with increment",
        "infinite series",
        "Student mixed the accumulated total with each added amount.",
        "Have students separate the first amount, repeated increments, and final total.",
    ),
    "inverse_operations_confusion": MisconceptionCatalogEntry(
        "inverse_operations_confusion",
        "Confusing inverse operations",
        "algebra",
        "Student struggled with undoing operations to isolate a variable.",
        "Review inverse operations with one-step and two-step equations.",
    ),
    "order_of_operations_confusion": MisconceptionCatalogEntry(
        "order_of_operations_confusion",
        "Order of operations confusion",
        "algebra",
        "Student applied operations in an order that changes the expression.",
        "Use a brief order-of-operations check before equation solving.",
    ),
    "variable_isolation_confusion": MisconceptionCatalogEntry(
        "variable_isolation_confusion",
        "Variable isolation confusion",
        "algebra",
        "Student was unsure how to get the variable alone.",
        "Model isolating the variable while keeping both sides balanced.",
    ),
    "combining_unlike_terms": MisconceptionCatalogEntry(
        "combining_unlike_terms",
        "Combining unlike terms",
        "algebra",
        "Student combined terms that do not have the same variable structure.",
        "Review like terms before multi-step equations.",
    ),
    "p_value_misinterpretation": MisconceptionCatalogEntry(
        "p_value_misinterpretation",
        "P-value misinterpretation",
        "statistics",
        "Student interpreted a p-value as the probability the hypothesis is true.",
        "Reteach p-values as evidence under the null hypothesis.",
    ),
    "confidence_interval_misinterpretation": MisconceptionCatalogEntry(
        "confidence_interval_misinterpretation",
        "Confidence interval misinterpretation",
        "statistics",
        "Student treated one interval as a probability statement about a fixed parameter.",
        "Contrast confidence procedures with probability for a single computed interval.",
    ),
    "null_hypothesis_confusion": MisconceptionCatalogEntry(
        "null_hypothesis_confusion",
        "Null hypothesis confusion",
        "statistics",
        "Student mixed up null and alternative hypothesis roles.",
        "Have students state the null and alternative before choosing a test.",
    ),
    "distribution_choice_confusion": MisconceptionCatalogEntry(
        "distribution_choice_confusion",
        "Distribution choice confusion",
        "statistics",
        "Student was unsure which distribution or test applies.",
        "Add a decision tree for choosing tests and distributions.",
    ),
    "derivative_integral_confusion": MisconceptionCatalogEntry(
        "derivative_integral_confusion",
        "Derivative/integral confusion",
        "calculus",
        "Student confused rates of change with accumulation.",
        "Review cues that distinguish differentiation from integration.",
    ),
    "chain_rule_confusion": MisconceptionCatalogEntry(
        "chain_rule_confusion",
        "Chain rule confusion",
        "calculus",
        "Student missed the inner-function derivative in a composite function.",
        "Use examples that label outside and inside functions before differentiating.",
    ),
    "critical_point_confusion": MisconceptionCatalogEntry(
        "critical_point_confusion",
        "Critical point confusion",
        "calculus",
        "Student was unsure how critical points relate to extrema.",
        "Review setting derivatives to zero and checking candidates.",
    ),
    "implicit_differentiation_confusion": MisconceptionCatalogEntry(
        "implicit_differentiation_confusion",
        "Implicit differentiation confusion",
        "calculus",
        "Student struggled to differentiate expressions involving both variables.",
        "Practice attaching dy/dx when differentiating y terms.",
    ),
    "force_velocity_confusion": MisconceptionCatalogEntry(
        "force_velocity_confusion",
        "Force/velocity confusion",
        "physics",
        "Student conflated force, velocity, and acceleration.",
        "Review Newton's second law separately from velocity relationships.",
    ),
    "unit_analysis_confusion": MisconceptionCatalogEntry(
        "unit_analysis_confusion",
        "Unit analysis confusion",
        "physics",
        "Student used or interpreted units inconsistently.",
        "Ask students to write units beside each quantity before solving.",
    ),
    "free_body_diagram_confusion": MisconceptionCatalogEntry(
        "free_body_diagram_confusion",
        "Free-body diagram confusion",
        "physics",
        "Student struggled to represent forces in a diagram.",
        "Add a diagram-first warmup for force problems.",
    ),
    "sign_convention_confusion": MisconceptionCatalogEntry(
        "sign_convention_confusion",
        "Sign convention confusion",
        "physics",
        "Student was unsure which direction should be positive or negative.",
        "Have students choose and state a sign convention before calculating.",
    ),
    "thesis_vs_summary_confusion": MisconceptionCatalogEntry(
        "thesis_vs_summary_confusion",
        "Thesis versus summary confusion",
        "essay",
        "Student substituted summary for an arguable thesis.",
        "Show examples that distinguish claims from summaries.",
    ),
    "weak_evidence_integration": MisconceptionCatalogEntry(
        "weak_evidence_integration",
        "Weak evidence integration",
        "essay",
        "Student struggled to connect evidence to the argument.",
        "Model a claim, evidence, and reasoning sentence chain.",
    ),
    "unclear_argument_structure": MisconceptionCatalogEntry(
        "unclear_argument_structure",
        "Unclear argument structure",
        "essay",
        "Student was unsure how to organize the argument.",
        "Provide a simple outline structure before drafting.",
    ),
    "prompt_misread": MisconceptionCatalogEntry(
        "prompt_misread",
        "Prompt misread",
        "essay",
        "Student appeared to misunderstand what the prompt asks.",
        "Ask students to restate the assignment prompt in their own words.",
    ),
    "first_step_uncertainty": MisconceptionCatalogEntry(
        "first_step_uncertainty",
        "First-step uncertainty",
        "general",
        "Student needed help beginning the problem without yet showing a specific misconception.",
        "Add a starter prompt that asks students to identify what is given and what is asked.",
    ),
    "formula_selection_confusion": MisconceptionCatalogEntry(
        "formula_selection_confusion",
        "Formula selection confusion",
        "general",
        "Student was unsure which tool or formula fits the problem.",
        "Add examples that compare when to use similar-looking formulas.",
    ),
    "vocabulary_confusion": MisconceptionCatalogEntry(
        "vocabulary_confusion",
        "Vocabulary confusion",
        "general",
        "Student was blocked by terminology in the question.",
        "Define key terms near the assignment instructions.",
    ),
    "answer_seeking_instead_of_attempt": MisconceptionCatalogEntry(
        "answer_seeking_instead_of_attempt",
        "Answer-seeking instead of an attempt",
        "general",
        "Student asked for the answer rather than showing work or asking a learning question.",
        "Require a first attempt or written question before higher-disclosure help.",
    ),
}
