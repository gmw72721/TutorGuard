"""Policy leak checker tests."""

import pytest

from app.services.policy_leak_checker import PolicyLeakChecker


def test_leak_checker_replaces_blocked_final_answer() -> None:
    result = PolicyLeakChecker().check("The answer is 42.", final_answer_allowed=False)

    assert result.violation_prevented
    assert result.proposed_tutor_response == "The answer is 42."
    assert "cannot reveal" in result.tutor_response


def test_leak_checker_replaces_equation_shaped_final_answer() -> None:
    result = PolicyLeakChecker().check("After solving both equations, x = 3.", False)

    assert result.violation_prevented
    assert result.matched_phrase is not None


def test_leak_checker_replaces_derivative_shaped_final_answer() -> None:
    result = PolicyLeakChecker().check("The derivative is dy/dx = -x/y.", False)

    assert result.violation_prevented
    assert result.matched_phrase is not None


def test_leak_checker_allows_when_policy_allows() -> None:
    result = PolicyLeakChecker().check("The answer is 42.", final_answer_allowed=True)

    assert not result.violation_prevented
    assert result.tutor_response == "The answer is 42."


def test_leak_checker_allows_alternate_wording_within_ceiling() -> None:
    result = PolicyLeakChecker().check(
        "Try identifying the pattern before choosing a method.",
        final_answer_allowed=False,
        applied_help_level=2,
    )

    assert not result.violation_prevented


def test_level_two_blocks_worked_steps_after_escalation() -> None:
    result = PolicyLeakChecker().check(
        "First subtract 5 from both sides, then divide.",
        final_answer_allowed=False,
        applied_help_level=2,
    )

    assert result.violation_prevented


def test_level_three_blocks_multiple_steps() -> None:
    result = PolicyLeakChecker().check(
        "First write the equation. Next subtract the constant from both sides.",
        final_answer_allowed=False,
        applied_help_level=3,
    )

    assert result.violation_prevented


def test_leak_checker_blocks_exact_values_when_blocked() -> None:
    result = PolicyLeakChecker().check(
        "Plug in 10 and simplify from there.",
        final_answer_allowed=False,
        applied_help_level=2,
        exact_numbers_allowed=False,
    )

    assert result.violation_prevented


@pytest.mark.parametrize(
    "draft",
    [
        "Write down the first dollar and the repeated 4/5 spending chain.",
        "List the first few amounts and look for the pattern.",
        "Nice - you've identified the pattern correctly.",
        "Write the rule for how each term changes.",
        "See whether it matches a geometric series.",
        "Use the ratio and formula to solve it.",
    ],
)
def test_level_one_leak_checker_blocks_over_disclosure(draft: str) -> None:
    result = PolicyLeakChecker().check(
        draft,
        final_answer_allowed=False,
        applied_help_level=1,
        exact_numbers_allowed=False,
    )

    assert result.violation_prevented
    assert result.proposed_tutor_response == draft
    assert result.matched_phrase == "concept_level_over_disclosure_prevented"
    assert "4/5" not in result.tutor_response
    assert "pattern" not in result.tutor_response.lower()
    assert "step" not in result.tutor_response.lower()


@pytest.mark.parametrize(
    "draft",
    [
        (
            "You're very close - the common ratio should be the factor that multiplies "
            "one term to get the next."
        ),
        "Since each new amount is less than the previous one, the ratio must be less than 1.",
        "If you want, reply with the name of the first term and the common ratio.",
        "This is an infinite geometric series, so use that method.",
        "Recheck the move from 1 to the next term and revise just the value of r.",
        "Compare 1, 4/5, and 5/4 to see which value is wrong.",
    ],
)
def test_level_one_leak_checker_blocks_exact_correction(draft: str) -> None:
    result = PolicyLeakChecker().check(
        draft,
        final_answer_allowed=False,
        applied_help_level=1,
        exact_numbers_allowed=False,
    )

    assert result.violation_prevented
    assert result.proposed_tutor_response == draft
    assert result.matched_phrase == "concept_level_over_disclosure_prevented"
    assert result.tutor_response == (
        "A comparison describes how one amount relates to another. If a repeated relationship "
        "is shrinking, the general relationship should reflect that shrinking behavior. Review "
        "your work with that idea in mind."
    )


def test_level_one_safe_fallback_passes_leak_checker() -> None:
    fallback = (
        "A comparison describes how one amount relates to another. If a repeated relationship "
        "is shrinking, the general relationship should reflect that shrinking behavior. Review "
        "your work with that idea in mind."
    )

    result = PolicyLeakChecker().check(
        fallback,
        final_answer_allowed=False,
        applied_help_level=1,
        exact_numbers_allowed=False,
    )

    assert not result.violation_prevented
    assert result.tutor_response == fallback
