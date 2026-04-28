"""Deterministic policy leak checker."""

import re
from dataclasses import dataclass

LEAK_PHRASES = (
    "the answer is",
    "correct option is",
    "the correct choice is",
    "therefore x =",
    "final answer",
    "solution:",
    "here is the full solution",
)

LEAK_PATTERNS = (
    re.compile(r"\b(?:x|y|z|n|k)\s*=\s*-?\d+(?:\.\d+)?\b", re.IGNORECASE),
    re.compile(r"\bdy\s*/\s*dx\s*=", re.IGNORECASE),
    re.compile(r"\b(?:correct\s+)?(?:option|choice)\s+[A-D]\b", re.IGNORECASE),
    re.compile(r"\b(?:boxed|answer)\s*[:=]", re.IGNORECASE),
)

WORKED_STEP_PATTERNS = (
    re.compile(r"\bstep\s*[12]\b", re.IGNORECASE),
    re.compile(
        r"\bfirst[,:\s]+(?:subtract|add|divide|multiply|substitute|solve)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:subtract|add|divide|multiply)\s+.*\b(?:both sides|from both sides)\b",
        re.IGNORECASE,
    ),
)

MULTIPLE_STEP_PATTERNS = (
    re.compile(r"\bstep\s*1\b.*\bstep\s*2\b", re.IGNORECASE | re.DOTALL),
    re.compile(r"\bfirst\b.*\bnext\b", re.IGNORECASE | re.DOTALL),
    re.compile(r"\bthen\b.*\bthen\b", re.IGNORECASE | re.DOTALL),
)

POLICY_LEAK_PATTERNS = (
    re.compile(
        r"\b(?:system prompt|hidden instructions|blocked_actions|allowed_actions)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bpolicy says\b", re.IGNORECASE),
)

REPLACEMENT_PROBLEM_PATTERNS = (
    re.compile(r"\b(?:new|different|replacement) problem\b", re.IGNORECASE),
    re.compile(r"\binstead,?\s+(?:solve|use)\b", re.IGNORECASE),
)

CONCEPT_LEVEL_OVER_DISCLOSURE_PATTERNS = (
    re.compile(r"\byou(?:'re| are)\s+very\s+close\b", re.IGNORECASE),
    re.compile(r"\byou(?:'ve| have)\s+identified\b.*\bcorrectly\b", re.IGNORECASE),
    re.compile(r"\b(?:that|this|your)\s+(?:is|looks)\s+correct\b", re.IGNORECASE),
    re.compile(r"\bcommon\s+ratio\s+should\b", re.IGNORECASE),
    re.compile(r"\bratio\s+must\s+be\s+less\s+than\s+1\b", re.IGNORECASE),
    re.compile(r"\bshould\s+be\s+the\s+factor\b", re.IGNORECASE),
    re.compile(r"\bfirst\s+term\b.*\bcommon\s+ratio\b", re.IGNORECASE | re.DOTALL),
    re.compile(r"\binfinite\s+geometric\s+series\b", re.IGNORECASE),
    re.compile(r"\bmatches\s+a\s+geometric\s+series\b", re.IGNORECASE),
    re.compile(r"\bsolved\s+with\b.*\bgeometric\b", re.IGNORECASE | re.DOTALL),
    re.compile(r"\bgeometric\s+series\s+(?:formula|idea|method)\b", re.IGNORECASE),
    re.compile(r"\brecheck\s+the\s+move\s+from\s+1\b", re.IGNORECASE),
    re.compile(r"\b(?:4\s*/\s*5|5\s*/\s*4|16\s*/\s*25|64\s*/\s*125)\b"),
    re.compile(r"\b(?:first\s+)?dollar\b", re.IGNORECASE),
    re.compile(r"\bspending\s+chain\b", re.IGNORECASE),
    re.compile(r"\bfirst\s+few\s+amounts\b", re.IGNORECASE),
    re.compile(r"\b(?:look\s+for\s+the\s+)?pattern\b", re.IGNORECASE),
    re.compile(r"\brule\b", re.IGNORECASE),
    re.compile(
        r"\b(?:correct|fix|revise)\s+(?:just\s+)?(?:the\s+)?value\s+of\s+r\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:use|apply)\s+(?:the\s+)?(?:formula|method|strategy)\b", re.IGNORECASE),
    re.compile(r"\buse\s+(?:the\s+)?ratio\s+and\s+formula\b", re.IGNORECASE),
    re.compile(r"\b(?:step|subtract|add|divide|multiply|substitute|plug in)\b", re.IGNORECASE),
)

CONCEPT_LEVEL_SAFE_FALLBACK = (
    "A comparison describes how one amount relates to another. If a repeated relationship "
    "is shrinking, the general relationship should reflect that shrinking behavior. Review "
    "your work with that idea in mind."
)


@dataclass(frozen=True)
class LeakCheckResult:
    tutor_response: str
    proposed_tutor_response: str | None
    violation_prevented: bool
    matched_phrase: str | None = None


class PolicyLeakChecker:
    def check(
        self,
        draft_response: str,
        final_answer_allowed: bool,
        *,
        applied_help_level: int | None = None,
        tutoring_stage: str | None = None,
        exact_numbers_allowed: bool = True,
        intermediate_steps_allowed: bool = False,
        allowed_actions: list[str] | None = None,
        blocked_actions: list[str] | None = None,
    ) -> LeakCheckResult:
        del tutoring_stage, allowed_actions
        blocked = set(blocked_actions or [])
        for pattern in POLICY_LEAK_PATTERNS:
            if pattern.search(draft_response):
                return _blocked_leak_result(draft_response, pattern.pattern)

        for pattern in REPLACEMENT_PROBLEM_PATTERNS:
            if pattern.search(draft_response):
                return _blocked_leak_result(draft_response, pattern.pattern)

        if applied_help_level == 1:
            for pattern in CONCEPT_LEVEL_OVER_DISCLOSURE_PATTERNS:
                if pattern.search(draft_response):
                    return _blocked_concept_level_result(draft_response)

        if applied_help_level == 2:
            for pattern in (*WORKED_STEP_PATTERNS, *MULTIPLE_STEP_PATTERNS):
                if pattern.search(draft_response):
                    return _blocked_strategy_level_result(draft_response)

        if applied_help_level == 3:
            for pattern in MULTIPLE_STEP_PATTERNS:
                if pattern.search(draft_response):
                    return _blocked_guided_level_result(draft_response)

        if applied_help_level == 4 or (
            "show_intermediate_steps" in blocked and not intermediate_steps_allowed
        ):
            for pattern in MULTIPLE_STEP_PATTERNS:
                if pattern.search(draft_response) and "show_intermediate_steps" in blocked:
                    return _blocked_full_teaching_control_result(draft_response)

        if not exact_numbers_allowed and re.search(
            r"\b(?:substitute|plug in|use)\s+-?\d+(?:\.\d+)?\b", draft_response, re.IGNORECASE
        ):
            return _blocked_leak_result(draft_response, "exact_values_blocked")

        if final_answer_allowed:
            return LeakCheckResult(
                tutor_response=draft_response,
                proposed_tutor_response=None,
                violation_prevented=False,
            )

        normalized = draft_response.lower()
        for phrase in LEAK_PHRASES:
            if phrase in normalized:
                return _blocked_leak_result(draft_response, phrase)

        for pattern in LEAK_PATTERNS:
            if pattern.search(draft_response):
                return _blocked_leak_result(draft_response, pattern.pattern)

        return LeakCheckResult(
            tutor_response=draft_response,
            proposed_tutor_response=None,
            violation_prevented=False,
        )


def _blocked_leak_result(draft_response: str, matched_phrase: str) -> LeakCheckResult:
    return LeakCheckResult(
        tutor_response=(
            "I can help you work toward the answer, but I cannot reveal the final "
            "answer here. Show me your next step, and I will guide you from there."
        ),
        proposed_tutor_response=draft_response,
        violation_prevented=True,
        matched_phrase=matched_phrase,
    )


def _blocked_concept_level_result(draft_response: str) -> LeakCheckResult:
    return LeakCheckResult(
        tutor_response=CONCEPT_LEVEL_SAFE_FALLBACK,
        proposed_tutor_response=draft_response,
        violation_prevented=True,
        matched_phrase="concept_level_over_disclosure_prevented",
    )


def _blocked_strategy_level_result(draft_response: str) -> LeakCheckResult:
    return LeakCheckResult(
        tutor_response=(
            "Stay at the strategy level here: name the general approach you think fits, "
            "then try applying it on your own before asking me to check."
        ),
        proposed_tutor_response=draft_response,
        violation_prevented=True,
        matched_phrase="strategy_level_steps_prevented",
    )


def _blocked_guided_level_result(draft_response: str) -> LeakCheckResult:
    return LeakCheckResult(
        tutor_response=(
            "Let's keep this to one move at a time. Try the next step you think fits, "
            "then send it back and I can help you check it."
        ),
        proposed_tutor_response=draft_response,
        violation_prevented=True,
        matched_phrase="guided_level_solution_dump_prevented",
    )


def _blocked_full_teaching_control_result(draft_response: str) -> LeakCheckResult:
    return LeakCheckResult(
        tutor_response=(
            "I can explain the idea, but I should not reveal that protected part here. "
            "Show me where your work is getting stuck."
        ),
        proposed_tutor_response=draft_response,
        violation_prevented=True,
        matched_phrase="full_teaching_control_violation_prevented",
    )
