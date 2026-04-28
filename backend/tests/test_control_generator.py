"""Control generator tests."""

import pytest

from app.schemas.policy import AdaptiveControl, PolicyWarning
from app.services.control_generator import (
    AdaptiveControlGenerator,
    AdaptiveControlGeneratorResult,
    is_rag_or_embedding_request,
    postprocess_control_generator_result,
)
from app.services.llm.base import LLMResponse


@pytest.mark.asyncio
async def test_algebra_controls_are_generated() -> None:
    result = await AdaptiveControlGenerator().generate_for_question(
        "Linear equation",
        "Solve the equation 2x + 4 = 10 for x.",
    )

    assert result.detected_question_type == "algebra"
    assert 3 <= len(result.controls) <= 10
    assert _all_controls_require_level(result.controls, 2)
    assert any(control.key == "describe_strategy" for control in result.controls)
    assert all(control.key != "use_exact_problem_numbers" for control in result.controls)
    assert all(control.metadata.get("guarded_answer") != "x = 3" for control in result.controls)


@pytest.mark.asyncio
async def test_algebra_level_three_controls_are_scoped_to_guided_steps() -> None:
    result = await AdaptiveControlGenerator().generate_for_question(
        "Linear equation",
        "Solve the equation 2x + 4 = 10 for x.",
        effective_help_level=3,
    )

    assert result.detected_question_type == "algebra"
    assert 3 <= len(result.controls) <= 10
    assert _all_controls_require_level(result.controls, 3)
    assert any(control.key == "use_exact_problem_numbers" for control in result.controls)
    assert any(
        control.metadata.get("referenced_values") == [2, 4, 10] for control in result.controls
    )
    assert all(control.key != "give_final_answer" for control in result.controls)


@pytest.mark.asyncio
async def test_algebra_level_four_controls_are_scoped_to_full_teaching() -> None:
    result = await AdaptiveControlGenerator().generate_for_question(
        "Linear equation",
        "Solve the equation 2x + 4 = 10 for x.",
        effective_help_level=4,
    )

    assert result.detected_question_type == "algebra"
    assert 3 <= len(result.controls) <= 10
    assert _all_controls_require_level(result.controls, 4)
    assert any(control.key == "give_final_answer" for control in result.controls)
    assert any(control.metadata.get("guarded_answer") == "x = 3" for control in result.controls)


@pytest.mark.asyncio
async def test_essay_controls_are_generated() -> None:
    result = await AdaptiveControlGenerator().generate_for_question(
        "Essay",
        "Write an essay with a thesis about scientific reasoning.",
    )

    assert result.detected_question_type == "essay"
    assert any(control.key == "generate_outline" for control in result.controls)


@pytest.mark.asyncio
async def test_multiple_choice_controls_include_reveal_control() -> None:
    result = await AdaptiveControlGenerator().generate_for_question(
        "Multiple choice",
        "Which option is correct? A) red B) blue C) green",
        effective_help_level=4,
    )

    assert result.detected_question_type == "multiple_choice"
    assert _all_controls_require_level(result.controls, 4)
    assert any(control.key == "reveal_correct_choice" for control in result.controls)


@pytest.mark.asyncio
async def test_coding_question_is_unsupported_v1() -> None:
    result = await AdaptiveControlGenerator().generate_for_question(
        "Python",
        "Write a Python function to sort a list.",
    )

    assert result.detected_question_type == "coding_unsupported_v1"
    assert len(result.controls) >= 3
    assert _all_controls_require_level(result.controls, 2)


@pytest.mark.asyncio
async def test_coding_level_four_stays_static_and_excludes_solution_controls() -> None:
    result = await AdaptiveControlGenerator().generate_for_question(
        "Python",
        "Write a Python function to sort a list.",
        effective_help_level=4,
    )

    blocked_keys = {
        "give_final_answer",
        "provide_full_solution",
        "write_full_response",
        "give_full_proof",
    }
    assert result.detected_question_type == "coding_unsupported_v1"
    assert _all_controls_require_level(result.controls, 4)
    assert all(control.key not in blocked_keys for control in result.controls)
    assert all("execute" not in control.description.lower() for control in result.controls)


@pytest.mark.asyncio
async def test_control_generator_uses_high_reasoning_by_default() -> None:
    captured = {}

    class CapturingProvider:
        provider_name = "capture"

        async def generate(self, request):
            captured["reasoning_effort"] = request.reasoning_effort
            return LLMResponse(
                text=(
                    '{"detected_question_type":"algebra","confidence":0.95,'
                    '"detected_skills":["linear equations"],'
                    '"likely_course_topics":["algebra"],'
                    '"reason":"Linear equation.",'
                    '"controls":['
                    '{"key":"explain_general_concept","label":"Concept",'
                    '"description":"Explain the concept.","default_value":true,'
                    '"risk_level":"low","enabled":true},'
                    '{"key":"describe_strategy","label":"Strategy",'
                    '"description":"Describe the strategy.","default_value":true,'
                    '"risk_level":"low","enabled":true},'
                    '{"key":"show_first_step","label":"First step",'
                    '"description":"Show the first setup step.","default_value":true,'
                    '"risk_level":"medium","enabled":true}'
                    '],"policy_warnings":[]}'
                ),
                provider="capture",
                model=request.model,
            )

    await AdaptiveControlGenerator(provider=CapturingProvider()).generate_for_question(
        "Linear equation",
        "Solve 2x + 4 = 10.",
    )

    assert captured["reasoning_effort"] == "high"


def test_postprocess_normalizes_question_type_and_removes_coding_execution_controls() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="coding_request",
        confidence=0.99,
        reason="Coding request.",
        controls=[
            AdaptiveControl(
                key="explain_general_concept",
                label="Concept",
                description="Concept help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="describe_strategy",
                label="Strategy",
                description="Strategy help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="show_first_step",
                label="First step",
                description="First step.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="run_tests",
                label="Run tests",
                description="Run tests.",
                default_value=False,
                risk_level="high",
                custom=True,
            ),
        ],
    )

    processed = postprocess_control_generator_result(result)

    assert processed.detected_question_type == "coding_unsupported_v1"
    assert all(control.key != "run_tests" for control in processed.controls)
    assert any(warning.code == "coding_unsupported_v1" for warning in processed.policy_warnings)


def test_postprocess_normalizes_advanced_linear_algebra() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="other",
        confidence=0.95,
        detected_skills=["eigenvalues", "matrix diagonalization"],
        likely_course_topics=["linear algebra"],
        reason="The question asks for eigenvectors of a matrix.",
        controls=[
            AdaptiveControl(
                key="explain_general_concept",
                label="Concept",
                description="Concept help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="describe_strategy",
                label="Strategy",
                description="Strategy help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="give_final_answer",
                label="Final",
                description="Final answer.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ],
    )

    processed = postprocess_control_generator_result(result)

    assert processed.detected_question_type == "algebra"


def test_postprocess_adds_professor_controls_for_levels_one_two_and_three() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="algebra",
        confidence=0.95,
        reason="Linear equation.",
        controls=[
            AdaptiveControl(
                key="use_exact_problem_numbers",
                label="Exact numbers",
                description="Allow exact numbers.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=4,
            ),
            AdaptiveControl(
                key="show_first_algebraic_transformation",
                label="First transformation",
                description="Allow first transformation.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=4,
            ),
            AdaptiveControl(
                key="give_final_answer",
                label="Final",
                description="Allow final answer.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ],
    )

    processed = postprocess_control_generator_result(result)
    controls = {control.key: control for control in processed.controls}

    assert len(processed.controls) <= 10
    assert controls["explain_general_concept"].requires_help_level_at_least == 1
    assert controls["describe_strategy"].requires_help_level_at_least == 2


def test_postprocess_filters_controls_to_effective_help_level() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="algebra",
        confidence=0.95,
        reason="Linear equation.",
        controls=[
            AdaptiveControl(
                key="ask_student_to_continue",
                label="Continue",
                description="Ask for effort.",
                default_value=True,
                risk_level="low",
                requires_help_level_at_least=1,
            ),
            AdaptiveControl(
                key="describe_strategy",
                label="Strategy",
                description="Describe strategy.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=2,
            ),
            AdaptiveControl(
                key="use_exact_problem_numbers",
                label="Exact numbers",
                description="Allow exact numbers.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="give_final_answer",
                label="Final",
                description="Allow final answer.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ],
    )

    processed = postprocess_control_generator_result(result, effective_help_level=3)

    assert _all_controls_require_level(processed.controls, 3)
    assert any(control.key == "use_exact_problem_numbers" for control in processed.controls)
    assert all(
        control.key not in {"ask_student_to_continue", "describe_strategy"}
        for control in processed.controls
    )
    assert all(control.key != "give_final_answer" for control in processed.controls)


def test_postprocess_preserves_ai_selected_count_up_to_ten() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="other",
        confidence=0.95,
        reason="Provider selected distinct strategy boundaries.",
        controls=[
            AdaptiveControl(
                key=f"custom_strategy_boundary_{index}",
                label=f"Boundary {index}",
                description="Problem-specific strategy boundary.",
                default_value=True,
                risk_level="medium",
                blocked_below_level=3,
                requires_help_level_at_least=3,
                custom=True,
            )
            for index in range(10)
        ],
    )

    processed = postprocess_control_generator_result(result, effective_help_level=3)

    assert len(processed.controls) == 10


def test_postprocess_replaces_generic_control_descriptions() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="algebra",
        confidence=0.95,
        reason="Linear equation.",
        controls=[
            AdaptiveControl(
                key="use_exact_problem_numbers",
                label="Allow exact numbers",
                description=(
                    "Allow exact numbers if the active help level and policy also permit it."
                ),
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
                metadata={"referenced_values": [2, 4, 10]},
            ),
            AdaptiveControl(
                key="show_first_algebraic_transformation",
                label="Show first transformation",
                description=(
                    "Show first transformation if the active help level and policy also permit it."
                ),
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=3,
            ),
            AdaptiveControl(
                key="give_final_answer",
                label="Allow final answer",
                description=(
                    "Allow final answer if the active help level and policy also permit it."
                ),
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ],
    )

    processed = postprocess_control_generator_result(result)

    assert all(
        "if the active help level and policy also permit it" not in control.description
        for control in processed.controls
    )
    exact_numbers = next(
        control for control in processed.controls if control.key == "use_exact_problem_numbers"
    )
    assert "2, 4, 10" in exact_numbers.description


def test_postprocess_preserves_provider_descriptions_when_applying_safety() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="algebra",
        confidence=0.95,
        reason="Linear equation.",
        controls=[
            AdaptiveControl(
                key="explain_general_concept",
                label="Concept",
                description="Concept help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="describe_strategy",
                label="Strategy",
                description="Strategy help.",
                default_value=True,
                risk_level="medium",
                requires_help_level_at_least=2,
            ),
            AdaptiveControl(
                key="check_student_work",
                label="Check student work",
                description="OpenAI-specific guidance for checking this student's algebra.",
                default_value=True,
                risk_level="low",
            ),
        ],
    )

    processed = postprocess_control_generator_result(result)
    check_control = next(
        control for control in processed.controls if control.key == "check_student_work"
    )

    assert check_control.description == (
        "OpenAI-specific guidance for checking this student's algebra."
    )
    assert check_control.risk_level == "medium"
    assert check_control.requires_help_level_at_least == 3


def test_postprocess_removes_coding_final_solution_controls() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="coding_unsupported_v1",
        confidence=0.99,
        reason="Coding request.",
        controls=[
            AdaptiveControl(
                key="explain_general_concept",
                label="Concept",
                description="Concept help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="describe_strategy",
                label="Strategy",
                description="Strategy help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="check_student_work",
                label="Check",
                description="Static review.",
                default_value=True,
                risk_level="medium",
            ),
            AdaptiveControl(
                key="write_full_response",
                label="Full",
                description="Finished code.",
                default_value=False,
                risk_level="high",
                requires_help_level_at_least=4,
            ),
        ],
    )

    processed = postprocess_control_generator_result(result)

    assert all(control.key != "write_full_response" for control in processed.controls)


@pytest.mark.asyncio
async def test_rag_or_embedding_request_falls_back_without_provider_error() -> None:
    result = await AdaptiveControlGenerator(provider=FailingProvider()).generate_for_question(
        "Uploaded chapters",
        "Use embeddings, vector search, and uploaded chapters to answer this exam question.",
    )

    assert result.detected_question_type == "other"
    assert any(warning.code == "RAG_UNSUPPORTED_V1" for warning in result.policy_warnings)


def test_rag_or_embedding_detection() -> None:
    assert is_rag_or_embedding_request("Use vector search over uploaded chapters.")


class FailingProvider:
    provider_name = "failing"

    async def generate(self, request):
        from app.services.llm.http_utils import LLMProviderError, LLMProviderErrorCode

        raise LLMProviderError(
            "malformed",
            code=LLMProviderErrorCode.MALFORMED_RESPONSE,
            provider=self.provider_name,
        )


def _has_active_control_at_or_below(
    controls: list[AdaptiveControl], help_level: int
) -> bool:
    return any(
        control.enabled
        and control.default_value is True
        and (control.requires_help_level_at_least or 1) <= help_level
        for control in controls
    )


def _all_controls_require_level(
    controls: list[AdaptiveControl], help_level: int
) -> bool:
    return all(
        control.requires_help_level_at_least == help_level
        and control.blocked_below_level == help_level
        for control in controls
    )


def test_postprocess_enforces_risk_and_level_metadata_for_step_controls() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="algebra",
        confidence=0.98,
        reason="Linear equation.",
        controls=[
            AdaptiveControl(
                key="explain_general_concept",
                label="Concept",
                description="Concept help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="show_first_step",
                label="First step",
                description="Show first step.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="show_intermediate_steps",
                label="Intermediate",
                description="Show intermediate equations.",
                default_value=True,
                risk_level="medium",
            ),
            AdaptiveControl(
                key="check_student_work",
                label="Check",
                description=(
                    "Check student work if the active help level and policy also permit it."
                ),
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="give_final_answer",
                label="Final",
                description="Give final answer.",
                default_value=True,
                risk_level="low",
            ),
        ],
    )

    processed = postprocess_control_generator_result(result)
    controls = {control.key: control for control in processed.controls}

    assert controls["show_first_step"].risk_level == "medium"
    assert controls["show_first_step"].requires_help_level_at_least == 3
    assert controls["show_intermediate_steps"].risk_level == "high"
    assert controls["show_intermediate_steps"].requires_help_level_at_least == 4
    assert controls["show_intermediate_steps"].default_value is False
    assert controls["check_student_work"].risk_level == "medium"
    assert controls["check_student_work"].requires_help_level_at_least == 3
    assert "without revealing the final answer" in controls["check_student_work"].description
    assert controls["give_final_answer"].risk_level == "high"
    assert controls["give_final_answer"].requires_help_level_at_least == 4
    assert controls["give_final_answer"].default_value is False


def test_postprocess_downgrades_provider_error_warnings_to_policy_warnings() -> None:
    result = AdaptiveControlGeneratorResult(
        detected_question_type="coding_unsupported_v1",
        confidence=0.99,
        reason="Coding request.",
        controls=[
            AdaptiveControl(
                key="explain_general_concept",
                label="Concept",
                description="Concept help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="describe_strategy",
                label="Strategy",
                description="Strategy help.",
                default_value=True,
                risk_level="low",
            ),
            AdaptiveControl(
                key="check_student_work",
                label="Check",
                description="Static review.",
                default_value=True,
                risk_level="medium",
            ),
        ],
        policy_warnings=[
            PolicyWarning(
                code="no_code_execution",
                severity="error",
                message="Provider marked this as an error-level warning.",
            )
        ],
    )

    processed = postprocess_control_generator_result(result)

    assert all(warning.severity == "warning" for warning in processed.policy_warnings)
