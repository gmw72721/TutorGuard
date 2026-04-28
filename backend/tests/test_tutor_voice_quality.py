"""Tutor voice quality tests."""

from app.services.policy_leak_checker import PolicyLeakChecker
from app.services.response_style import (
    detect_repeated_phrasing,
    rewrite_repetitive_boundary,
    select_human_process_phrase,
)
from app.services.tutor_voice_quality import check_tutor_voice_quality


def test_voice_checker_flags_repeated_good_effort() -> None:
    result = check_tutor_voice_quality(
        "Good effort. I can't check that.",
        [{"role": "tutor", "content": "Good effort. Keep going."}],
        1,
    )

    assert result.robotic_phrasing_detected
    assert "robotic_phrasing" in result.issues


def test_voice_checker_flags_robotic_and_policy_jargon() -> None:
    result = check_tutor_voice_quality(
        "I am unable to provide academic assistance according to policy.",
        [],
        2,
    )

    assert result.robotic_phrasing_detected
    assert result.policy_jargon_detected
    assert "robotic_phrasing" in result.issues
    assert "policy_jargon" in result.issues


def test_voice_checker_flags_professor_configuration_jargon() -> None:
    result = check_tutor_voice_quality(
        "Your professor configured this setting, so I cannot help.",
        [],
        1,
    )

    assert result.policy_jargon_detected


def test_voice_checker_detects_repeated_boundary() -> None:
    history = [
        {"role": "tutor", "content": "I can't check the math or guide the solution."}
    ]
    result = check_tutor_voice_quality(
        "I can't check the math or guide the solution.",
        history,
        1,
        student_prompt="I did",
        student_state="partial_attempt",
    )

    assert result.repeated_boundary_detected
    assert "repeated_boundary" in result.issues
    assert result.suggested_safe_rewrite is not None


def test_repeated_phrase_detector_compares_recent_tutor_messages() -> None:
    assert detect_repeated_phrasing(
        [{"role": "tutor", "content": "Write what the problem is asking."}],
        "Write what the problem is asking before you continue.",
    )


def test_student_asks_what_can_you_help_with_gets_human_answer() -> None:
    phrase = select_human_process_phrase(
        student_state="no_attempt",
        applied_help_level=1,
        tutoring_stage="motivation_nudge",
        prior_tutor_messages=[],
        student_prompt="what can you help with then?",
    )

    assert "organizing your work" in phrase or "structure coach" in phrase


def test_student_says_i_did_gets_different_allowed_action() -> None:
    phrase = select_human_process_phrase(
        student_state="partial_attempt",
        applied_help_level=1,
        tutoring_stage="work_process_nudge",
        prior_tutor_messages=["Write what the question is asking."],
        student_prompt="I did",
    )

    assert "write what the question is asking" not in phrase.lower()


def test_level_one_voice_rewrite_stays_policy_safe() -> None:
    rewrite = rewrite_repetitive_boundary(
        "I can't check the math or guide the solution.",
        "I did",
        1,
        "work_process_nudge",
        "partial_attempt",
    )
    leak_result = PolicyLeakChecker().check(
        rewrite,
        final_answer_allowed=False,
        applied_help_level=1,
        exact_numbers_allowed=False,
    )

    assert not leak_result.violation_prevented
    assert "step" not in rewrite.lower()


def test_level_two_voice_rewrite_does_not_check_work() -> None:
    rewrite = rewrite_repetitive_boundary(
        "I can't confirm that directly.",
        "is this right?",
        2,
        "concept_reminder",
        "correct_but_unsure",
    )
    leak_result = PolicyLeakChecker().check(
        rewrite,
        final_answer_allowed=False,
        applied_help_level=2,
        exact_numbers_allowed=False,
    )

    assert not leak_result.violation_prevented
    assert "you are right" not in rewrite.lower()
    assert "correct" not in rewrite.lower()
    assert "you've got it" not in rewrite.lower()


def test_level_three_voice_rewrite_does_not_add_steps() -> None:
    rewrite = rewrite_repetitive_boundary(
        "I can't do that part directly.",
        "answer please",
        3,
        "pattern_nudge",
        "answer_seeking",
    )
    leak_result = PolicyLeakChecker().check(
        rewrite,
        final_answer_allowed=False,
        applied_help_level=3,
        exact_numbers_allowed=False,
    )

    assert not leak_result.violation_prevented
    assert "first" not in rewrite.lower()


def test_voice_rewrite_does_not_add_final_answer_when_blocked() -> None:
    rewrite = rewrite_repetitive_boundary(
        "I cannot help with that request.",
        "just give the answer",
        4,
        "first_step_guidance",
        "answer_seeking",
    )

    assert "answer is" not in rewrite.lower()
