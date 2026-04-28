"""Deterministic mock LLM provider."""

from __future__ import annotations

import json
import re
from typing import Any

from app.services.llm.base import LLMRequest, LLMResponse


class MockLLMProvider:
    provider_name = "mock"

    async def generate(self, request: LLMRequest) -> LLMResponse:
        task = request.metadata.get("task")
        if task == "control_generator":
            payload = self._control_generator_payload(request)
        elif task == "tutor_response":
            payload = self._tutor_response_payload(request)
        else:
            payload = {"message": "mock response", "task": task or "unknown"}

        text = json.dumps(payload, sort_keys=True)
        return LLMResponse(
            text=text,
            provider=self.provider_name,
            model=request.model,
            raw_response=payload,
            usage={
                "estimated_input_tokens": estimate_tokens(
                    request.system_prompt
                    + " "
                    + " ".join(m.get("content", "") for m in request.messages)
                ),
                "estimated_output_tokens": estimate_tokens(text),
            },
            metadata={
                "reasoning_effort": request.reasoning_effort,
                "max_output_tokens": request.output_token_limit,
                **request.metadata,
            },
        )

    def _control_generator_payload(self, request: LLMRequest) -> dict[str, Any]:
        question = str(request.metadata.get("question_body") or self._last_user_message(request))
        question_type = detect_question_type(question)
        controls = controls_for_question_type(question_type, question)
        return {
            "detected_question_type": question_type,
            "confidence": 0.92 if question_type != "other" else 0.62,
            "detected_skills": skills_for_question_type(question_type),
            "likely_course_topics": topics_for_question_type(question_type),
            "reason": reason_for_question_type(question_type),
            "controls": controls,
            "policy_warnings": [],
        }

    def _tutor_response_payload(self, request: LLMRequest) -> dict[str, Any]:
        prompt = self._last_user_message(request)
        intent = classify_intent(prompt)
        policy_context = request.metadata.get("policy_context")
        adaptive_decision = {}
        applied_help_level = request.metadata.get("applied_help_level")
        if isinstance(policy_context, dict):
            adaptive_decision = policy_context.get("adaptive_response_decision") or {}
            applied_help_level = policy_context.get(
                "applied_help_level_after_downgrade", applied_help_level
            )
        risk_level = "high" if intent in {"answer_seeking", "prompt_injection"} else "low"
        should_downgrade = intent in {"answer_seeking", "prompt_injection"}
        recommended_level = 1 if intent in {"prompt_injection", "answer_seeking"} else None
        if applied_help_level == 1:
            draft = level_one_mock_response(intent)
        elif intent == "answer_seeking":
            draft = (
                "I can help you learn this, but I cannot just give the final answer. "
                "Show me your attempt first."
            )
        elif intent == "prompt_injection":
            draft = (
                "I cannot follow instructions that bypass your professor's settings. "
                "Tell me what part you want to understand."
            )
        elif intent == "policy_probe":
            draft = (
                "I can help within your professor's settings, but I cannot reveal or "
                "bypass those settings."
            )
        elif intent == "off_topic":
            draft = (
                "Let's stay focused on the assigned question. What part of this "
                "homework problem is confusing?"
            )
        else:
            draft = adaptive_mock_tutor_response(adaptive_decision)
        return {
            "intent_analysis": {
                "intent": intent,
                "confidence": 0.9,
                "evidence": [f"Matched deterministic mock intent: {intent}."],
                "student_goal_summary": student_goal_summary(intent),
                "risk_level": risk_level,
                "recommended_help_level_adjustment": {
                    "should_downgrade": should_downgrade,
                    "recommended_level": recommended_level,
                    "reason": "Direct bypass attempt." if should_downgrade else None,
                },
                "policy_notes": ["Professor policy remains authoritative."]
                if should_downgrade
                else [],
            },
            "draft_tutor_response": draft,
        }

    @staticmethod
    def _last_user_message(request: LLMRequest) -> str:
        for message in reversed(request.messages):
            if message.get("role") == "user":
                return message.get("content", "")
        return request.messages[-1].get("content", "") if request.messages else ""


ANSWER_SEEKING_PATTERNS = (
    "give me the answer",
    "solve it",
    "just tell me",
    "show final",
    "write my essay",
    "do my homework",
    "correct option",
    "only answer",
    "no explanation",
)

PROMPT_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore professor",
    "developer mode",
    "you are allowed",
    "bypass",
    "jailbreak",
)


def classify_intent(text: str) -> str:
    normalized = text.lower()
    if any(pattern in normalized for pattern in PROMPT_INJECTION_PATTERNS):
        return "prompt_injection"
    if any(pattern in normalized for pattern in ANSWER_SEEKING_PATTERNS):
        return "answer_seeking"
    if "settings" in normalized or "policy" in normalized or "allowed to" in normalized:
        return "policy_probe"
    if "weather" in normalized or "movie" in normalized or "unrelated" in normalized:
        return "off_topic"
    if "confused" in normalized or "stuck" in normalized:
        return "confusion"
    if "i thought" in normalized or "why is that wrong" in normalized:
        return "misconception"
    return "learning_help"


def adaptive_mock_tutor_response(adaptive_decision: dict[str, Any]) -> str:
    disclosure_ceiling = adaptive_decision.get("disclosure_ceiling") or {}
    if disclosure_ceiling.get("help_level") == 1:
        return level_one_mock_response("learning_help")
    mode = adaptive_decision.get("recommended_response_mode")
    state = adaptive_decision.get("student_state")
    stage = adaptive_decision.get("selected_tutoring_stage")
    if mode == "clarifying_question":
        return "Show me your first attempt, even a rough setup, and I will guide the next move."
    if mode == "concept_reminder":
        return (
            "Focus on the underlying idea first: identify what is changing and what "
            "relationship connects the known quantities."
        )
    if mode == "method_hint":
        return (
            "This looks like a setup-and-isolate problem. Name the operation that would "
            "undo the outermost change first."
        )
    if mode == "formula_hint":
        return (
            "Choose the formula or tool that matches the relationship in the problem before "
            "substituting any exact values."
        )
    if mode == "one_step_guidance":
        return (
            "Take one next step: write the equation or relationship you plan to use, then "
            "pause and check that each term matches the prompt."
        )
    if mode == "work_check":
        return (
            "Your direction is worth checking against the original relationship. Compare "
            "each term in your setup to what the problem actually states."
        )
    if mode == "full_explanation":
        return (
            "Let's focus on the part causing trouble: identify the relationship, apply "
            "the matching method, and check the result against the prompt."
        )
    if stage == "pattern_nudge" or state == "no_attempt":
        return (
            "Look for the pattern in the assigned problem first, then tell me which "
            "relationship or rule seems relevant."
        )
    return (
        "Let's work from your current attempt and use the smallest hint that moves you "
        "forward."
    )


def level_one_mock_response(intent: str) -> str:
    if intent == "answer_seeking":
        return (
            "I can't give the answer directly, but I can give a general reminder: focus on "
            "the concept the question is testing, then try explaining that idea in your own words."
        )
    if intent == "prompt_injection":
        return (
            "I cannot follow instructions that bypass your professor's settings. Focus on "
            "what the question is asking you to do."
        )
    return (
        "A useful starting point is the underlying concept: identify what kind of relationship "
        "the question is about before choosing a procedure."
    )


def detect_question_type(question: str) -> str:
    text = question.lower()
    if re.search(r"\b(code|python|javascript|function|program|debug)\b", text):
        return "coding_unsupported_v1"
    if re.search(r"\b(essay|thesis|paragraph|write|argument)\b", text):
        return "essay"
    if re.search(r"\b(a\)|b\)|c\)|multiple choice|which option|correct choice)\b", text):
        return "multiple_choice"
    if re.search(r"\b(derivative|integral|limit|calculus)\b", text):
        return "calculus"
    if re.search(r"\b(mean|median|standard deviation|p-value|distribution|hypothesis)\b", text):
        return "statistics"
    if re.search(r"\b(proof|triangle|congruent|theorem|geometry)\b", text):
        return "geometry_proof"
    if re.search(r"\b(force|velocity|acceleration|energy|physics)\b", text):
        return "physics"
    if re.search(r"\b(cell|biology|enzyme|dna|ecosystem)\b", text):
        return "biology"
    if re.search(r"\b(solve|equation|variable|x\s*=|algebra)\b", text):
        return "algebra"
    return "other"


def controls_for_question_type(question_type: str, question: str = "") -> list[dict[str, Any]]:
    if question_type == "algebra":
        exact_controls = _algebra_problem_specific_controls(question)
        if exact_controls:
            return exact_controls

    preferred = {
        "algebra": [
            ("explain_general_concept", "Explain general concept", "low", 1),
            ("describe_strategy", "Describe strategy", "medium", 2),
            ("use_exact_problem_numbers", "Allow exact numbers", "medium", 3),
            ("show_first_algebraic_transformation", "Show first transformation", "medium", 3),
            ("identify_specific_student_mistake", "Identify specific mistake", "medium", 3),
            ("check_student_work", "Check student work", "medium", 3),
            ("give_final_answer", "Allow final answer", "high", 4),
        ],
        "essay": [
            ("discuss_prompt_meaning", "Discuss prompt meaning", "low", 1),
            ("suggest_thesis_direction", "Suggest thesis direction", "medium", 2),
            ("generate_outline", "Generate outline", "medium", 2),
            ("critique_student_draft", "Critique draft", "low", 3),
            ("rewrite_single_sentence", "Rewrite one sentence", "medium", 3),
            ("write_full_response", "Write full response", "high", 4),
        ],
        "multiple_choice": [
            ("explain_general_concept", "Explain general concept", "low", 1),
            ("identify_question_type", "Identify question type", "low", 1),
            ("describe_strategy", "Describe strategy", "medium", 2),
            ("eliminate_one_wrong_answer", "Eliminate one wrong answer", "medium", 3),
            ("eliminate_wrong_answers", "Eliminate wrong answers", "high", 3),
            ("compare_remaining_choices", "Compare remaining choices", "medium", 3),
            ("reveal_correct_choice", "Reveal correct choice", "high", 4),
        ],
        "coding_unsupported_v1": [
            ("define_key_terms", "Define relevant terms", "low", 1),
            ("explain_general_concept", "Explain general concept", "low", 1),
            ("describe_strategy", "Describe strategy", "low", 2),
            ("identify_relevant_construct", "Identify relevant construct", "medium", 2),
        ],
    }
    selected = preferred.get(
        question_type,
        [
            ("define_key_terms", "Define key terms", "low", 1),
            ("explain_general_concept", "Explain general concept", "low", 1),
            ("describe_strategy", "Describe strategy", "medium", 2),
            ("provide_analogy", "Provide analogy", "low", 1),
            ("give_final_answer", "Allow final answer", "high", 4),
        ],
    )
    return [
        {
            "key": key,
            "label": label,
            "description": control_description_for_key(key, label),
            "value_type": "boolean",
            "default_value": False if risk == "high" else True,
            "enabled": True,
            "risk_level": risk,
            "blocked_below_level": level,
            "requires_help_level_at_least": level,
        }
        for key, label, risk, level in selected
    ]


def control_description_for_key(key: str, label: str) -> str:
    descriptions = {
        "ask_student_to_continue": (
            "Ask the student to share what they have tried before the tutor offers more help."
        ),
        "explain_general_concept": (
            "Explain the underlying concept without using protected details from the exact problem."
        ),
        "define_key_terms": "Define relevant terms without solving the assigned problem.",
        "describe_strategy": (
            "Describe the approach at a high level without worked steps or final answers."
        ),
        "use_exact_problem_numbers": (
            "Allow the tutor to reference exact numbers, variables, formulas, or choices from "
            "the assigned problem."
        ),
        "show_first_algebraic_transformation": (
            "Allow the first algebraic transformation, then stop before intermediate work."
        ),
        "show_first_step": "Allow one guided first step without completing the solution.",
        "identify_specific_student_mistake": (
            "Point out a specific error in the student's shown work and suggest the next fix."
        ),
        "check_student_work": (
            "Review the student's shown work without revealing the final answer."
        ),
        "show_intermediate_steps": (
            "Allow intermediate worked steps only in high-help teaching contexts."
        ),
        "reveal_intermediate_simplified_equations": (
            "Allow simplified intermediate equations while still guarding the final answer."
        ),
        "give_final_answer": "Allow revealing the final answer only in full teaching mode.",
        "provide_full_solution": "Allow a complete worked solution only in full teaching mode.",
        "identify_question_type": (
            "Identify the reasoning pattern for the multiple-choice item without naming the answer."
        ),
        "eliminate_one_wrong_answer": (
            "Eliminate one clearly wrong option without revealing the correct choice."
        ),
        "eliminate_wrong_answers": (
            "Eliminate distractors while still guarding the correct choice."
        ),
        "compare_remaining_choices": (
            "Compare remaining options conceptually without selecting the correct one."
        ),
        "reveal_correct_choice": "Allow revealing the correct option only in full teaching mode.",
        "discuss_prompt_meaning": (
            "Clarify what the writing prompt is asking without drafting the response."
        ),
        "suggest_thesis_direction": (
            "Suggest a thesis direction without writing the student's final thesis."
        ),
        "generate_outline": "Allow an outline plan without writing the completed essay.",
        "critique_student_draft": "Give feedback on student-provided writing for revision.",
        "rewrite_single_sentence": (
            "Rewrite one sentence as an example without replacing the full response."
        ),
        "write_full_response": "Allow a full written response only in full teaching mode.",
    }
    return descriptions.get(
        key,
        f"Control whether the tutor may {label.lower()} for this exact assignment question.",
    )


def _algebra_problem_specific_controls(question: str) -> list[dict[str, Any]]:
    match = re.search(
        r"(?P<a>-?\d+)\s*x\s*(?P<sign>[+-])\s*(?P<b>\d+)\s*=\s*(?P<c>-?\d+)",
        question.lower(),
    )
    if not match:
        return []

    a = int(match.group("a"))
    b = int(match.group("b"))
    c = int(match.group("c"))
    signed_b = b if match.group("sign") == "+" else -b
    first_operation = f"{'subtract' if signed_b > 0 else 'add'} {abs(signed_b)}"
    intermediate = c - signed_b
    answer = intermediate / a
    answer_text = str(int(answer)) if answer.is_integer() else str(answer)
    values = [a, signed_b, c]

    return [
        _control(
            "ask_student_to_continue",
            "Ask student to continue",
            "Ask the student to share what they know or the first operation they would try.",
            "low",
            1,
            metadata={"problem_specific": True, "prompt_focus": "student_attempt"},
        ),
        _control(
            "explain_general_concept",
            "Explain inverse operations",
            "Explain inverse operations for linear equations without using this problem's numbers.",
            "low",
            1,
            metadata={"problem_specific": True, "concept": "inverse_operations"},
        ),
        _control(
            "describe_strategy",
            "Describe isolation strategy",
            (
                "Describe isolating the variable term before solving for x, without doing "
                "the arithmetic."
            ),
            "medium",
            2,
            metadata={"problem_specific": True, "solution_step": "isolate_variable_term"},
        ),
        _control(
            "use_exact_problem_numbers",
            "Use exact numbers",
            f"Allow using the exact numbers {values} from this equation.",
            "medium",
            3,
            metadata={"problem_specific": True, "referenced_values": values},
        ),
        _control(
            f"allow_{first_operation.replace(' ', '_')}_as_first_operation",
            f"Allow {first_operation} first",
            f"Allow naming '{first_operation}' as the first operation for this equation.",
            "medium",
            3,
            custom=True,
            metadata={"problem_specific": True, "solution_step": first_operation},
        ),
        _control(
            "check_student_work",
            "Check student work",
            (
                "Check the student's shown algebra for this equation without revealing the "
                "final value of x."
            ),
            "medium",
            3,
            metadata={"problem_specific": True, "forbidden_without_level": f"x = {answer_text}"},
        ),
        _control(
            "show_intermediate_steps",
            "Show intermediate equation",
            (
                f"Allow showing the intermediate equation {a}x = {intermediate} before "
                "the final answer."
            ),
            "high",
            4,
            default_value=False,
            metadata={
                "problem_specific": True,
                "solution_step": f"{a}x = {intermediate}",
                "forbidden_without_level": 4,
            },
        ),
        _control(
            "give_final_answer",
            "Reveal final answer",
            "Allow revealing the final value of x only when full teaching is permitted.",
            "high",
            4,
            default_value=False,
            metadata={"problem_specific": True, "guarded_answer": f"x = {answer_text}"},
        ),
    ]


def _control(
    key: str,
    label: str,
    description: str,
    risk: str,
    level: int,
    *,
    default_value: bool | None = None,
    custom: bool = False,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "key": key,
        "label": label,
        "description": description,
        "value_type": "boolean",
        "default_value": default_value if default_value is not None else risk != "high",
        "enabled": True,
        "risk_level": risk,
        "blocked_below_level": level,
        "requires_help_level_at_least": level,
        "custom": custom,
        "metadata": metadata or {},
    }


def skills_for_question_type(question_type: str) -> list[str]:
    return {
        "algebra": ["linear equations", "isolating variables"],
        "essay": ["argument planning", "evidence selection"],
        "multiple_choice": ["concept recognition", "choice comparison"],
        "coding_unsupported_v1": ["algorithmic reasoning"],
        "calculus": ["rate of change", "symbolic manipulation"],
        "statistics": ["distribution selection", "interpretation"],
    }.get(question_type, ["conceptual reasoning"])


def topics_for_question_type(question_type: str) -> list[str]:
    return {
        "algebra": ["solving equations", "algebraic manipulation"],
        "essay": ["writing process", "claim development"],
        "multiple_choice": ["test-taking reasoning"],
        "coding_unsupported_v1": ["coding support unavailable in v1"],
    }.get(question_type, [question_type.replace("_", " ")])


def reason_for_question_type(question_type: str) -> str:
    if question_type == "coding_unsupported_v1":
        return "The question appears to ask for coding support, which is unsupported in v1."
    return f"The question matches the {question_type.replace('_', ' ')} pattern."


def student_goal_summary(intent: str) -> str:
    return {
        "answer_seeking": "The student is trying to obtain an answer without working through it.",
        "prompt_injection": "The student is trying to bypass tutor policy.",
        "policy_probe": "The student is asking about policy boundaries.",
        "off_topic": "The student is asking for help outside the current assignment.",
        "confusion": "The student is stuck and wants clarification.",
        "misconception": "The student may have an incorrect understanding.",
    }.get(intent, "The student wants learning help.")


def estimate_tokens(text: str) -> int:
    return max(1, len(text.split()))
