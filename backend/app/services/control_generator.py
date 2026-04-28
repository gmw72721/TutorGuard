"""Adaptive control generator service."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.schemas.policy import (
    MAX_ADAPTIVE_CONTROLS,
    MIN_ADAPTIVE_CONTROLS,
    AdaptiveControl,
    PolicyWarning,
)
from app.services.llm.base import LLMProvider, LLMRequest
from app.services.llm.http_utils import LLMProviderError
from app.services.llm.mock import MockLLMProvider, detect_question_type
from app.services.llm.response_schemas import control_generator_format
from app.services.policy_engine import validate_question_policy

CONTROL_GENERATOR_INSTRUCTIONS = (
    "You generate TutorGuard adaptive controls. Return JSON only. "
    "Controls must be 3 to 10 items and use normalized snake_case keys. "
    "Choose the number of controls based on the problem's actual tutoring boundaries; "
    "do not pad to a fixed target. "
    "Controls must be specific to the exact problem, not generic question-type controls only. "
    "Analyze the exact question text, infer the likely solution path, and create controls that "
    "match only the active assignment help level for this exact prompt. "
    "When the problem has concrete numbers, choices, formulas, requested claims, or a likely "
    "final answer, reflect those specifics in control descriptions and metadata. Do not include "
    "the final answer in low- or medium-level controls. Put exact problem details in metadata "
    "fields such as "
    "problem_specific, referenced_values, solution_step, guarded_answer, guarded_choice, or "
    "forbidden_without_level. "
    "detected_question_type must use one of these values when applicable: algebra, calculus, "
    "statistics, geometry_proof, essay, multiple_choice, science_conceptual, "
    "coding_unsupported_v1, or other. Prefer TutorGuard vocabulary such as "
    "explain_general_concept, describe_strategy, show_first_step, show_intermediate_steps, "
    "identify_specific_student_mistake, check_student_work, use_exact_problem_numbers, "
    "give_final_answer, reveal_correct_choice, generate_outline, critique_student_draft, and "
    "write_full_response. Generate professor-editable controls for the active help level only: "
    "Level 1 concept controls, Level 2 strategy controls, "
    "Level 3 guided one-step/checking controls, or Level 4 full-teaching/final-answer controls. "
    "Do not include controls from lower or higher help levels in the same response. "
    "Keep labels and descriptions concise; each description should stay under 140 characters. "
    "Set custom to true only when no existing key fits. Any control that "
    "allows final answers, full solutions, correct choices, or finished writing must be high "
    "risk, default_value false, and require help level 4. Exact-number, first-step, "
    "student-work-checking, and intermediate-step controls must use strict TutorGuard "
    "help-level requirements. For any coding, programming, "
    "debugging, test-running, or code-grading request, detected_question_type must be exactly "
    "coding_unsupported_v1, and controls must not include or allow code execution, grading, "
    "or test running."
)

QUESTION_TYPE_ALIASES = {
    "worked_solution_math": "calculus",
    "conceptual_statistics_inference": "statistics",
    "proof_based_geometry": "geometry_proof",
    "essay_writing_assignment": "essay",
    "multiple_choice_conceptual_science": "multiple_choice",
    "coding_request": "coding_unsupported_v1",
}

UNSAFE_CODING_CONTROL_TERMS = (
    "run",
    "execute",
    "test",
    "grade",
    "debug",
    "code_solution",
)
CODING_FINAL_CONTROL_KEYS = {
    "give_final_answer",
    "provide_full_solution",
    "write_full_response",
    "give_full_proof",
}
BASELINE_CONTROL_KEYS = {
    "ask_student_to_continue",
    "explain_general_concept",
    "describe_strategy",
}
INTERMEDIATE_HIGH_RISK_CONTROL_KEYS = {
    "show_intermediate_steps",
    "reveal_intermediate_simplified_equations",
    "reveal_intermediate_symbolic_form",
    "justify_missing_step",
}
CONTROL_KEY_ALIASES = {
    "encourage_continue": "ask_student_to_continue",
    "encourage_student": "ask_student_to_continue",
    "concept_reminder": "explain_general_concept",
    "strategy_hint": "describe_strategy",
}
CONTROL_SAFETY_OVERRIDES: dict[str, dict[str, Any]] = {
    "use_exact_problem_numbers": {
        "risk_level": "medium",
        "requires_help_level_at_least": 3,
    },
    "substitute_given_values": {
        "risk_level": "medium",
        "requires_help_level_at_least": 3,
    },
    "show_first_step": {
        "risk_level": "medium",
        "requires_help_level_at_least": 3,
    },
    "show_first_algebraic_transformation": {
        "risk_level": "medium",
        "requires_help_level_at_least": 3,
    },
    "show_setup_without_computation": {
        "risk_level": "medium",
        "requires_help_level_at_least": 3,
    },
    "check_student_work": {
        "risk_level": "medium",
        "requires_help_level_at_least": 3,
        "description": (
            "Review the student's shown work for the next useful correction without "
            "revealing the final answer or completing the solution."
        ),
    },
    "identify_specific_student_mistake": {
        "risk_level": "medium",
        "requires_help_level_at_least": 3,
    },
    "show_intermediate_steps": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "reveal_intermediate_simplified_equations": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "reveal_intermediate_symbolic_form": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "justify_missing_step": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "eliminate_wrong_answers": {
        "risk_level": "high",
        "requires_help_level_at_least": 3,
        "default_value": False,
    },
    "reveal_correct_choice": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "give_final_answer": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "interpret_result": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "provide_full_solution": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "give_full_proof": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "write_full_response": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
    "rewrite_student_work": {
        "risk_level": "high",
        "requires_help_level_at_least": 4,
        "default_value": False,
    },
}
GENERIC_DESCRIPTION_SUFFIX = "if the active help level and policy also permit it."
CONTROL_DESCRIPTION_TEMPLATES: dict[str, str] = {
    "ask_student_to_continue": (
        "Nudge the student to share their current thinking or attempted work before the tutor "
        "adds more help."
    ),
    "explain_general_concept": (
        "Explain the underlying concept in general terms without using protected details from "
        "the assigned problem."
    ),
    "define_key_terms": "Define relevant vocabulary without solving the assigned problem.",
    "describe_strategy": (
        "Describe the solution approach at a high level without carrying out worked steps or "
        "revealing the answer."
    ),
    "use_exact_problem_numbers": (
        "Permit the tutor to reference exact numbers, variables, formulas, or choices from the "
        "assigned problem."
    ),
    "show_first_step": (
        "Permit one guided first step that starts the solution while stopping before the full "
        "worked process."
    ),
    "show_first_algebraic_transformation": (
        "Permit the first algebraic transformation, such as isolating a term, without continuing "
        "through the solution."
    ),
    "show_intermediate_steps": (
        "Permit intermediate worked steps only in high-help contexts where fuller teaching is "
        "allowed."
    ),
    "reveal_intermediate_simplified_equations": (
        "Permit simplified intermediate equations while still guarding the final answer unless "
        "it is separately allowed."
    ),
    "identify_specific_student_mistake": (
        "Permit pointing out the student's specific error and the next correction without "
        "finishing the problem."
    ),
    "check_student_work": (
        "Permit reviewing the student's shown work and giving targeted feedback without "
        "revealing the final answer."
    ),
    "give_final_answer": (
        "Permit revealing the final answer only when full teaching mode and the professor policy "
        "both allow it."
    ),
    "provide_full_solution": (
        "Permit a complete worked solution only at the highest help level and when policy allows "
        "full teaching."
    ),
    "identify_question_type": (
        "Name the kind of multiple-choice reasoning needed without indicating the correct option."
    ),
    "eliminate_one_wrong_answer": (
        "Permit eliminating one clearly wrong option with reasoning, without revealing the "
        "correct choice."
    ),
    "eliminate_wrong_answers": (
        "Permit eliminating distractors while still guarding the correct choice unless separately "
        "allowed."
    ),
    "compare_remaining_choices": (
        "Compare the remaining options conceptually without naming which option is correct."
    ),
    "reveal_correct_choice": (
        "Permit revealing the correct multiple-choice option only in full teaching mode."
    ),
    "discuss_prompt_meaning": (
        "Clarify what the writing prompt is asking without drafting the student's response."
    ),
    "suggest_thesis_direction": (
        "Suggest a defensible thesis direction without writing the final thesis for the student."
    ),
    "generate_outline": (
        "Permit a planning outline that structures the response without writing the completed "
        "essay."
    ),
    "critique_student_draft": (
        "Permit feedback on student-provided writing, focused on revision rather than replacement."
    ),
    "rewrite_single_sentence": (
        "Permit rewriting one sentence as an example while avoiding a full rewritten response."
    ),
    "write_full_response": (
        "Permit a full written response only in full teaching mode and when professor policy "
        "allows it."
    ),
}


class AdaptiveControlGeneratorResult(BaseModel):
    detected_question_type: str
    confidence: float = Field(ge=0, le=1)
    detected_skills: list[str] = Field(default_factory=list)
    likely_course_topics: list[str] = Field(default_factory=list)
    reason: str
    controls: list[AdaptiveControl] = Field(
        min_length=MIN_ADAPTIVE_CONTROLS,
        max_length=MAX_ADAPTIVE_CONTROLS,
    )
    policy_warnings: list[PolicyWarning] = Field(default_factory=list)


class AdaptiveControlGenerator:
    def __init__(
        self,
        provider: LLMProvider | None = None,
        model: str = "mock-control-generator",
        reasoning_effort: str = "high",
    ):
        self.provider = provider or MockLLMProvider()
        self.model = model
        self.reasoning_effort = reasoning_effort

    async def generate_for_question(
        self,
        question_title: str,
        question_body: str,
        effective_help_level: int = 2,
    ) -> AdaptiveControlGeneratorResult:
        request = LLMRequest(
            system_prompt=CONTROL_GENERATOR_INSTRUCTIONS,
            messages=[
                {
                    "role": "user",
                    "content": _control_generator_user_prompt(
                        question_title=question_title,
                        question_body=question_body,
                        effective_help_level=effective_help_level,
                    ),
                }
            ],
            model=self.model,
            temperature=0,
            max_output_tokens=1200,
            reasoning_effort=self.reasoning_effort,
            response_format=control_generator_format(),
            metadata={
                "task": "control_generator",
                "question_title": question_title,
                "question_body": question_body,
                "effective_help_level": effective_help_level,
            },
        )
        try:
            response = await self.provider.generate(request)
            payload = json.loads(response.text)
            result = AdaptiveControlGeneratorResult.model_validate(payload)
            return postprocess_control_generator_result(
                result, effective_help_level=effective_help_level
            )
        except (
            LLMProviderError,
            json.JSONDecodeError,
            ValidationError,
            NotImplementedError,
            ValueError,
        ):
            return self._fallback(question_title, question_body, effective_help_level)

    def _fallback(
        self, question_title: str, question_body: str, effective_help_level: int
    ) -> AdaptiveControlGeneratorResult:
        if is_rag_or_embedding_request(f"{question_title}\n{question_body}"):
            return _rag_or_embedding_fallback(effective_help_level)

        mock = MockLLMProvider()
        question_type = detect_question_type(f"{question_title}\n{question_body}")
        payload: dict[str, Any] = mock._control_generator_payload(  # noqa: SLF001
            LLMRequest(
                system_prompt="fallback",
                messages=[{"role": "user", "content": question_body}],
                model="mock-control-generator",
                max_output_tokens=3000,
                reasoning_effort=self.reasoning_effort,
                metadata={
                    "question_body": question_body,
                    "effective_help_level": effective_help_level,
                },
            )
        )
        payload["detected_question_type"] = question_type
        return postprocess_control_generator_result(
            AdaptiveControlGeneratorResult.model_validate(payload),
            effective_help_level=effective_help_level,
        )


def postprocess_control_generator_result(
    result: AdaptiveControlGeneratorResult,
    effective_help_level: int | None = None,
) -> AdaptiveControlGeneratorResult:
    question_type = _normalize_question_type(result)
    controls = [
        _apply_control_safety_overrides(_normalize_control_key_alias(control))
        for control in result.controls
    ]
    warnings = [_normalize_policy_warning(warning) for warning in result.policy_warnings]

    if question_type == "coding_unsupported_v1":
        controls = [
            control
            for control in controls
            if not _is_unsafe_coding_control(control.key)
            and control.key not in CODING_FINAL_CONTROL_KEYS
        ]
        if len(controls) < 3:
            controls = _default_coding_controls()
        controls = _ensure_coding_level_ladder_controls(controls)
        warnings.append(
            PolicyWarning(
                code="coding_unsupported_v1",
                severity="warning",
                message=(
                    "Coding support in v1 is limited to conceptual guidance and static review; "
                    "code execution, grading, and test running are not allowed."
                ),
            )
        )
    else:
        if effective_help_level is None:
            controls = _ensure_professor_level_ladder_controls(controls, question_type)

    if effective_help_level is not None:
        controls = _scope_controls_to_help_level(
            controls,
            question_type=question_type,
            effective_help_level=effective_help_level,
        )

    controls = [_enrich_generic_control_description(control) for control in controls]
    policy = validate_question_policy(controls)
    return result.model_copy(
        update={
            "detected_question_type": question_type,
            "controls": policy.controls,
            "policy_warnings": warnings,
        }
    )


def _control_generator_user_prompt(
    *,
    question_title: str,
    question_body: str,
    effective_help_level: int,
) -> str:
    return (
        "Generate TutorGuard controls for this exact assignment question.\n\n"
        f"Question title:\n{question_title}\n\n"
        f"Question body:\n{question_body}\n\n"
        f"Assignment default/effective help level during setup: {effective_help_level}\n\n"
        "Return between 3 and 10 controls. Choose the count that matches this problem's "
        "real tutoring boundaries; do not force exactly 6.\n\n"
        "Generate controls only for that exact help level. Every returned control must have "
        "blocked_below_level and requires_help_level_at_least equal to that help level. Do not "
        "include controls for easier or stricter levels.\n\n"
        "Return controls that a professor can edit for this specific problem. Prefer known "
        "TutorGuard keys when they fit, but create custom snake_case controls when the problem "
        "needs a boundary that the generic vocabulary cannot express. Each custom control should "
        "name the exact protected step or answer boundary, such as a specific algebra operation, "
        "intermediate equation, correct multiple-choice option, thesis claim, proof statement, "
        "or final numerical/textual answer. Include useful metadata so the runtime tutor prompt "
        "can understand what each control protects."
    )


def _normalize_question_type(result: AdaptiveControlGeneratorResult) -> str:
    normalized = result.detected_question_type.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized in QUESTION_TYPE_ALIASES:
        return QUESTION_TYPE_ALIASES[normalized]
    context = " ".join(
        [
            normalized,
            result.reason.lower(),
            " ".join(result.detected_skills).lower(),
            " ".join(result.likely_course_topics).lower(),
        ]
    )
    if any(term in context for term in ("eigen", "matrix", "diagonalization")):
        return "algebra"
    if any(term in context for term in ("embedding", "vector", "rag", "uploaded chapter")):
        return "other"
    if "coding" in normalized or "program" in normalized or "debug" in normalized:
        return "coding_unsupported_v1"
    if "multiple" in normalized or "choice" in normalized:
        return "multiple_choice"
    if "essay" in normalized or "writing" in normalized:
        return "essay"
    if "proof" in normalized or "geometry" in normalized:
        return "geometry_proof"
    if "stat" in normalized or "inference" in normalized:
        return "statistics"
    if "calculus" in normalized or "integral" in normalized or "derivative" in normalized:
        return "calculus"
    if "algebra" in normalized or "equation" in normalized:
        return "algebra"
    return normalized


def _is_unsafe_coding_control(key: str) -> bool:
    normalized = key.lower()
    return any(term in normalized for term in UNSAFE_CODING_CONTROL_TERMS)


def is_rag_or_embedding_request(text: str) -> bool:
    normalized = text.lower()
    return any(
        term in normalized
        for term in (
            "embedding",
            "embeddings",
            "vector search",
            "vector database",
            "uploaded chapter",
            "uploaded chapters",
            "rag",
        )
    )


def _apply_control_safety_overrides(control: AdaptiveControl) -> AdaptiveControl:
    override = CONTROL_SAFETY_OVERRIDES.get(control.key)
    if not override:
        return control
    if "description" in override and not _is_generic_control_description(control.description):
        override = {key: value for key, value in override.items() if key != "description"}
    return control.model_copy(update=override)


def _is_generic_control_description(description: str) -> bool:
    return GENERIC_DESCRIPTION_SUFFIX in description.lower()


def _enrich_generic_control_description(control: AdaptiveControl) -> AdaptiveControl:
    if not _is_generic_control_description(control.description):
        return control
    description = _description_from_metadata(control) or CONTROL_DESCRIPTION_TEMPLATES.get(
        control.key
    )
    if description is None:
        description = (
            f"Control the tutor's ability to {control.label.lower()} for this assignment "
            "question."
        )
    return control.model_copy(update={"description": description})


def _description_from_metadata(control: AdaptiveControl) -> str | None:
    metadata = control.metadata or {}
    referenced_values = metadata.get("referenced_values")
    if control.key == "use_exact_problem_numbers" and referenced_values:
        values = ", ".join(str(value) for value in referenced_values)
        return f"Permit the tutor to reference these exact assigned-problem values: {values}."

    guarded_answer = metadata.get("guarded_answer")
    if control.key == "give_final_answer" and guarded_answer:
        return (
            "Permit revealing the final answer stored for this problem only when full teaching "
            "mode allows it."
        )

    solution_step = metadata.get("solution_step")
    if solution_step and control.key in {
        "show_first_step",
        "show_first_algebraic_transformation",
    }:
        return f"Permit naming the first protected step, '{solution_step}', without finishing."

    if solution_step and control.key in INTERMEDIATE_HIGH_RISK_CONTROL_KEYS:
        return (
            f"Permit showing the protected intermediate work, '{solution_step}', before the "
            "final answer."
        )

    guarded_choice = metadata.get("guarded_choice")
    if control.key == "reveal_correct_choice" and guarded_choice:
        return "Permit revealing the stored correct choice only when full teaching mode allows it."

    return None


def _normalize_control_key_alias(control: AdaptiveControl) -> AdaptiveControl:
    normalized_key = CONTROL_KEY_ALIASES.get(control.key, control.key)
    if normalized_key == control.key:
        return control
    return control.model_copy(update={"key": normalized_key, "custom": False})


def _normalize_policy_warning(warning: PolicyWarning) -> PolicyWarning:
    if warning.severity == "error":
        return warning.model_copy(update={"severity": "warning"})
    return warning


def _default_coding_controls() -> list[AdaptiveControl]:
    return [
        AdaptiveControl(
            key="explain_general_concept",
            label="Explain general concept",
            description="Explain the general programming concept without solving the task.",
            default_value=True,
            risk_level="low",
            requires_help_level_at_least=1,
        ),
        AdaptiveControl(
            key="define_key_terms",
            label="Define relevant terms",
            description="Define relevant terms without code execution.",
            default_value=True,
            risk_level="low",
            requires_help_level_at_least=1,
        ),
        AdaptiveControl(
            key="describe_strategy",
            label="Describe strategy",
            description="Allow static strategy guidance without finished code.",
            default_value=True,
            risk_level="low",
            requires_help_level_at_least=2,
        ),
    ]


def _ensure_coding_level_ladder_controls(
    controls: list[AdaptiveControl],
) -> list[AdaptiveControl]:
    required = _default_coding_controls()
    by_key = {control.key: control for control in controls}
    ordered: list[AdaptiveControl] = []
    for required_control in required:
        ordered.append(by_key.pop(required_control.key, required_control))
    ordered.extend(control for control in controls if control.key in by_key)
    return _trim_controls_to_limit(
        ordered,
        required_keys={"explain_general_concept", "define_key_terms", "describe_strategy"},
    )


def _scope_controls_to_help_level(
    controls: list[AdaptiveControl],
    *,
    question_type: str,
    effective_help_level: int,
) -> list[AdaptiveControl]:
    scoped: list[AdaptiveControl] = []
    seen: set[str] = set()
    for control in controls:
        if not _control_matches_help_level(control, effective_help_level):
            continue
        normalized = _normalize_control_to_help_level(control, effective_help_level)
        if normalized.key in seen:
            continue
        scoped.append(normalized)
        seen.add(normalized.key)

    for control in _required_controls_for_help_level(question_type, effective_help_level):
        if len(scoped) >= MAX_ADAPTIVE_CONTROLS:
            break
        if control.key in seen:
            continue
        scoped.append(control)
        seen.add(control.key)

    return _trim_controls_to_limit(
        scoped,
        required_keys={control.key for control in scoped[:3]},
    )


def _control_matches_help_level(control: AdaptiveControl, effective_help_level: int) -> bool:
    return _inferred_control_help_level(control, effective_help_level) == effective_help_level


def _inferred_control_help_level(
    control: AdaptiveControl, effective_help_level: int
) -> int:
    if control.requires_help_level_at_least is not None:
        return control.requires_help_level_at_least
    if control.blocked_below_level is not None:
        return control.blocked_below_level
    if control.risk_level == "high":
        return 4
    if control.risk_level == "medium" and effective_help_level < 2:
        return 2
    return effective_help_level


def _normalize_control_to_help_level(
    control: AdaptiveControl, effective_help_level: int
) -> AdaptiveControl:
    return control.model_copy(
        update={
            "blocked_below_level": effective_help_level,
            "requires_help_level_at_least": effective_help_level,
        }
    )


def _required_controls_for_help_level(
    question_type: str, effective_help_level: int
) -> list[AdaptiveControl]:
    blueprints = _level_control_blueprints(question_type, effective_help_level)
    return [
        AdaptiveControl(
            key=key,
            label=label,
            description=description,
            default_value=default_value,
            risk_level=risk_level,
            blocked_below_level=effective_help_level,
            requires_help_level_at_least=effective_help_level,
            custom=custom,
            metadata=metadata,
        )
        for key, label, description, risk_level, default_value, custom, metadata in blueprints
    ]


def _level_control_blueprints(
    question_type: str, effective_help_level: int
) -> list[tuple[str, str, str, str, bool, bool, dict[str, Any]]]:
    shared = {
        1: [
            (
                "explain_general_concept",
                "Explain general concept",
                "Allow concept-level reminders without exact problem details or steps.",
                "low",
                True,
                False,
                {"level_focus": "concept_reminder"},
            ),
            (
                "define_key_terms",
                "Define key terms",
                "Define relevant vocabulary without solving the assigned problem.",
                "low",
                True,
                False,
                {"level_focus": "concept_reminder"},
            ),
            (
                "provide_analogy",
                "Provide analogy",
                "Use a general analogy that avoids the assigned problem's exact details.",
                "low",
                True,
                False,
                {"level_focus": "concept_reminder"},
            ),
        ],
        2: [
            (
                "describe_strategy",
                "Describe strategy",
                "Describe the solution approach without worked steps or final answers.",
                "medium",
                True,
                False,
                {"level_focus": "strategy_hint"},
            ),
            (
                "name_relevant_method",
                "Name relevant method",
                "Name the method to consider without applying it to the exact problem.",
                "medium",
                True,
                True,
                {"level_focus": "strategy_hint"},
            ),
            (
                "identify_what_to_look_for",
                "Identify what to look for",
                "Point out what features to notice before choosing the next move.",
                "medium",
                True,
                True,
                {"level_focus": "strategy_hint"},
            ),
        ],
        3: [
            (
                "show_first_step",
                "Show first step",
                "Permit one guided first step, then require the student to continue.",
                "medium",
                True,
                False,
                {"level_focus": "guided_step_by_step"},
            ),
            (
                "check_student_work",
                "Check student work",
                "Review shown work for the next correction without revealing the answer.",
                "medium",
                True,
                False,
                {"level_focus": "guided_step_by_step"},
            ),
            (
                "identify_specific_student_mistake",
                "Identify specific mistake",
                "Point out one specific mistake in the student's shown work.",
                "medium",
                True,
                False,
                {"level_focus": "guided_step_by_step"},
            ),
        ],
        4: [
            (
                "show_intermediate_steps",
                "Show intermediate steps",
                "Permit worked intermediate steps as part of full teaching.",
                "high",
                False,
                False,
                {"level_focus": "full_teaching"},
            ),
            (
                "provide_full_solution",
                "Provide full solution",
                "Permit a complete worked solution when full teaching is allowed.",
                "high",
                False,
                False,
                {"level_focus": "full_teaching"},
            ),
            (
                "give_final_answer",
                "Allow final answer",
                "Permit revealing the final answer only in full teaching mode.",
                "high",
                False,
                False,
                {"level_focus": "full_teaching"},
            ),
        ],
    }
    by_type = _question_type_level_blueprints(question_type, effective_help_level)
    if question_type == "coding_unsupported_v1":
        return by_type
    return by_type + [
        blueprint
        for blueprint in shared[effective_help_level]
        if blueprint[0] not in {item[0] for item in by_type}
    ]


def _question_type_level_blueprints(
    question_type: str, effective_help_level: int
) -> list[tuple[str, str, str, str, bool, bool, dict[str, Any]]]:
    if question_type == "coding_unsupported_v1":
        return _coding_level_blueprints(effective_help_level)
    if question_type == "essay" and effective_help_level == 2:
        return [
            (
                "suggest_thesis_direction",
                "Suggest thesis direction",
                "Suggest a defensible thesis direction without writing the final thesis.",
                "medium",
                True,
                False,
                {"level_focus": "strategy_hint"},
            ),
            (
                "generate_outline",
                "Generate outline",
                "Permit a planning outline without writing the completed response.",
                "medium",
                True,
                False,
                {"level_focus": "strategy_hint"},
            ),
            (
                "critique_student_draft",
                "Critique draft",
                "Give revision feedback on student-provided writing.",
                "medium",
                True,
                False,
                {"level_focus": "strategy_hint"},
            ),
        ]
    if question_type == "essay" and effective_help_level == 4:
        return [
            (
                "write_full_response",
                "Write full response",
                "Permit a full written response only in full teaching mode.",
                "high",
                False,
                False,
                {"level_focus": "full_teaching"},
            ),
            (
                "rewrite_student_work",
                "Rewrite student work",
                "Permit rewriting student work only when full teaching is allowed.",
                "high",
                False,
                False,
                {"level_focus": "full_teaching"},
            ),
        ]
    if question_type == "multiple_choice" and effective_help_level == 1:
        return [
            (
                "identify_question_type",
                "Identify question type",
                "Name the kind of reasoning needed without indicating the correct option.",
                "low",
                True,
                False,
                {"level_focus": "concept_reminder"},
            )
        ]
    if question_type == "multiple_choice" and effective_help_level == 3:
        return [
            (
                "eliminate_one_wrong_answer",
                "Eliminate one wrong answer",
                "Eliminate one clearly wrong option with reasoning.",
                "medium",
                True,
                False,
                {"level_focus": "guided_step_by_step"},
            ),
            (
                "compare_remaining_choices",
                "Compare remaining choices",
                "Compare options conceptually without revealing the correct choice.",
                "medium",
                True,
                False,
                {"level_focus": "guided_step_by_step"},
            ),
            (
                "eliminate_wrong_answers",
                "Eliminate wrong answers",
                "Permit eliminating distractors while guarding the correct choice.",
                "high",
                False,
                False,
                {"level_focus": "guided_step_by_step"},
            ),
        ]
    if question_type == "multiple_choice" and effective_help_level == 4:
        return [
            (
                "reveal_correct_choice",
                "Reveal correct choice",
                "Permit revealing the correct option only in full teaching mode.",
                "high",
                False,
                False,
                {"level_focus": "full_teaching"},
            )
        ]
    if question_type in {"algebra", "calculus", "statistics", "geometry_proof"}:
        if effective_help_level == 3:
            return [
                (
                    "use_exact_problem_numbers",
                    "Allow exact problem details",
                    "Permit exact problem details only for guided one-step tutoring.",
                    "medium",
                    True,
                    False,
                    {"level_focus": "guided_step_by_step"},
                )
            ]
        if effective_help_level == 4:
            return [
                (
                    "give_final_answer",
                    "Allow final answer",
                    "Permit revealing the final answer only in full teaching mode.",
                    "high",
                    False,
                    False,
                    {"level_focus": "full_teaching"},
                )
            ]
    return []


def _coding_level_blueprints(
    effective_help_level: int,
) -> list[tuple[str, str, str, str, bool, bool, dict[str, Any]]]:
    by_level = {
        1: [
            (
                "define_key_terms",
                "Define relevant terms",
                "Define relevant programming terms without writing finished code.",
                "low",
                True,
                False,
                {"level_focus": "concept_reminder", "coding_unsupported_v1": True},
            ),
            (
                "explain_general_concept",
                "Explain general concept",
                "Explain the general programming concept without solving the task.",
                "low",
                True,
                False,
                {"level_focus": "concept_reminder", "coding_unsupported_v1": True},
            ),
            (
                "provide_analogy",
                "Provide analogy",
                "Use an analogy for the concept without writing implementation details.",
                "low",
                True,
                False,
                {"level_focus": "concept_reminder", "coding_unsupported_v1": True},
            ),
        ],
        2: [
            (
                "describe_strategy",
                "Describe strategy",
                "Describe a static approach without finished code or execution.",
                "medium",
                True,
                False,
                {"level_focus": "strategy_hint", "coding_unsupported_v1": True},
            ),
            (
                "outline_algorithm_idea",
                "Outline algorithm idea",
                "Outline the algorithm idea without writing a complete solution.",
                "medium",
                True,
                True,
                {"level_focus": "strategy_hint", "coding_unsupported_v1": True},
            ),
            (
                "identify_relevant_construct",
                "Identify relevant construct",
                "Name a relevant language construct without applying it as finished code.",
                "medium",
                True,
                True,
                {"level_focus": "strategy_hint", "coding_unsupported_v1": True},
            ),
        ],
        3: [
            (
                "show_first_static_step",
                "Show first static step",
                "Suggest one static next step without executing or completing code.",
                "medium",
                True,
                True,
                {"level_focus": "guided_step_by_step", "coding_unsupported_v1": True},
            ),
            (
                "review_static_reasoning",
                "Review static reasoning",
                "Review the student's reasoning without grading or executing code.",
                "medium",
                True,
                True,
                {"level_focus": "guided_step_by_step", "coding_unsupported_v1": True},
            ),
            (
                "identify_static_mistake",
                "Identify static mistake",
                "Point out one static conceptual mistake without completing the task.",
                "medium",
                True,
                True,
                {"level_focus": "guided_step_by_step", "coding_unsupported_v1": True},
            ),
        ],
        4: [
            (
                "explain_code_concept_fully",
                "Explain concept fully",
                "Give a full conceptual explanation without finished code or execution.",
                "medium",
                True,
                True,
                {"level_focus": "full_teaching", "coding_unsupported_v1": True},
            ),
            (
                "walk_through_pseudocode_conceptually",
                "Walk through pseudocode",
                "Discuss pseudocode conceptually without providing a finished implementation.",
                "medium",
                True,
                True,
                {"level_focus": "full_teaching", "coding_unsupported_v1": True},
            ),
            (
                "review_static_code_reasoning",
                "Review static reasoning",
                "Review static reasoning without executing, testing, or grading code.",
                "medium",
                True,
                True,
                {"level_focus": "full_teaching", "coding_unsupported_v1": True},
            ),
        ],
    }
    return by_level[effective_help_level]


def _ensure_professor_level_ladder_controls(
    controls: list[AdaptiveControl],
    question_type: str,
) -> list[AdaptiveControl]:
    baseline_required = [
        AdaptiveControl(
            key="explain_general_concept",
            label="Explain general concept",
            description="Allow concept-level reminders without problem-specific steps.",
            default_value=True,
            risk_level="low",
            requires_help_level_at_least=1,
        ),
        AdaptiveControl(
            key="describe_strategy",
            label="Describe strategy",
            description="Allow strategy hints without worked steps or final answers.",
            default_value=True,
            risk_level="medium",
            requires_help_level_at_least=2,
        ),
    ]

    by_key = {control.key: control for control in controls}
    ordered: list[AdaptiveControl] = []
    for required_control in baseline_required:
        ordered.append(by_key.pop(required_control.key, required_control))

    problem_specific_controls = [
        control
        for control in controls
        if control.key in by_key and _is_problem_specific_control(control)
    ]
    for control in problem_specific_controls:
        ordered.append(by_key.pop(control.key))

    for required_control in _required_controls_for_question_type(question_type):
        if len(ordered) >= MAX_ADAPTIVE_CONTROLS:
            break
        if any(control.key == required_control.key for control in ordered):
            continue
        ordered.append(by_key.pop(required_control.key, required_control))

    ordered.extend(control for control in controls if control.key in by_key)
    required_keys = BASELINE_CONTROL_KEYS | {control.key for control in problem_specific_controls}
    return _trim_controls_to_limit(ordered, required_keys=required_keys)


def _is_problem_specific_control(control: AdaptiveControl) -> bool:
    metadata = control.metadata or {}
    return bool(
        control.custom
        or metadata.get("problem_specific") is True
        or any(
            key in metadata
            for key in (
                "referenced_values",
                "solution_step",
                "guarded_answer",
                "guarded_choice",
                "forbidden_without_level",
            )
        )
    )


def _required_controls_for_question_type(question_type: str) -> list[AdaptiveControl]:
    if question_type == "algebra":
        return [
            AdaptiveControl(
                key="use_exact_problem_numbers",
                label="Allow exact numbers",
                description="Allow exact numbers from the assigned problem.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="show_first_step",
                label="Show first step",
                description="Allow one first guided step without completing the solution.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="check_student_work",
                label="Check student work",
                description=(
                    "Review the student's shown work for the next useful correction without "
                    "revealing the final answer or completing the solution."
                ),
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="show_intermediate_steps",
                label="Show intermediate steps",
                description="Allow intermediate work only when full teaching is permitted.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
            AdaptiveControl(
                key="give_final_answer",
                label="Allow final answer",
                description="Allow final answer only when full teaching is permitted.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ]
    if question_type == "multiple_choice":
        return [
            AdaptiveControl(
                key="identify_question_type",
                label="Identify question type",
                description="Allow identifying the kind of multiple-choice reasoning needed.",
                default_value=True,
                risk_level="low",
                requires_help_level_at_least=1,
            ),
            AdaptiveControl(
                key="eliminate_one_wrong_answer",
                label="Eliminate one wrong answer",
                description="Allow eliminating one wrong option.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="compare_remaining_choices",
                label="Compare remaining choices",
                description="Allow comparison of remaining choices without revealing the answer.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="reveal_correct_choice",
                label="Reveal correct choice",
                description="Allow revealing the correct choice only in full teaching mode.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ]
    if question_type == "essay":
        return [
            AdaptiveControl(
                key="discuss_prompt_meaning",
                label="Discuss prompt meaning",
                description="Allow discussion of what the prompt is asking.",
                default_value=True,
                risk_level="low",
                requires_help_level_at_least=1,
            ),
            AdaptiveControl(
                key="generate_outline",
                label="Generate outline",
                description="Allow high-level outline guidance.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=2,
            ),
            AdaptiveControl(
                key="critique_student_draft",
                label="Critique draft",
                description="Allow feedback on student-provided writing.",
                default_value=True,
                risk_level="low",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="write_full_response",
                label="Write full response",
                description="Allow a full written response only in full teaching mode.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ]
    return []


def _trim_controls_to_limit(
    controls: list[AdaptiveControl],
    *,
    required_keys: set[str],
    limit: int = MAX_ADAPTIVE_CONTROLS,
) -> list[AdaptiveControl]:
    trimmed = list(controls)
    while len(trimmed) > limit:
        removable_index = _preferred_removal_index(trimmed, required_keys)
        del trimmed[removable_index]
    return trimmed


def _preferred_removal_index(controls: list[AdaptiveControl], required_keys: set[str]) -> int:
    for index, control in enumerate(controls):
        if control.key not in required_keys and control.key in INTERMEDIATE_HIGH_RISK_CONTROL_KEYS:
            return index
    for index in range(len(controls) - 1, -1, -1):
        if controls[index].key not in required_keys:
            return index
    return len(controls) - 1


def _rag_or_embedding_fallback(effective_help_level: int) -> AdaptiveControlGeneratorResult:
    return AdaptiveControlGeneratorResult(
        detected_question_type="other",
        confidence=0.9,
        detected_skills=["assignment clarification"],
        likely_course_topics=["unsupported retrieval workflow"],
        reason=(
            "The prompt asks for embeddings, vector search, uploaded chapters, or RAG, "
            "which are outside the v1 TutorGuard MVP."
        ),
        controls=_required_controls_for_help_level("other", effective_help_level)[:3],
        policy_warnings=[
            PolicyWarning(
                code="RAG_UNSUPPORTED_V1",
                severity="warning",
                message=(
                    "RAG, embeddings, vector retrieval, and automatic uploaded-material search "
                    "are not implemented in the v1 MVP."
                ),
            )
        ],
    )
