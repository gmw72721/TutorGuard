"""Material policy schema tests."""

from app.schemas.material import (
    MaterialCreate,
    MaterialType,
    MaterialUseMode,
    ProfessorApprovalStatus,
    StudentExposurePolicy,
    VisibilityScope,
)
from app.services.material_policy import can_use_material_for_student_help


def test_solution_defaults_to_professor_only_and_never_expose() -> None:
    material = MaterialCreate(
        title="Solution",
        material_type=MaterialType.solution,
        raw_text="Instructor-only solution.",
    )

    assert material.visibility_scope == VisibilityScope.professor_only
    assert material.student_exposure_policy == StudentExposurePolicy.never_expose


def test_lecture_notes_defaults_allow_concept_background() -> None:
    material = MaterialCreate(
        title="Notes",
        material_type=MaterialType.lecture_notes,
        raw_text="Concept notes.",
    )

    assert material.visibility_scope == VisibilityScope.student_help_allowed
    assert material.allowed_help_levels_json == [1, 2, 3, 4]
    assert MaterialUseMode.concept_background in material.allowed_use_modes_json


def test_rubric_defaults_to_policy_only() -> None:
    material = MaterialCreate(
        title="Rubric",
        material_type=MaterialType.rubric,
        raw_text="Rubric text.",
    )

    assert material.visibility_scope == VisibilityScope.tutor_policy_only
    assert (
        material.student_exposure_policy
        == StudentExposurePolicy.use_for_policy_but_do_not_quote
    )


def test_explicit_solution_requires_policy_and_controls() -> None:
    material = MaterialCreate(
        title="Solution",
        material_type=MaterialType.solution,
        raw_text="Solution text.",
        visibility_scope=VisibilityScope.student_help_allowed,
        professor_approval_status=ProfessorApprovalStatus.approved,
        student_exposure_policy=StudentExposurePolicy.can_use_freely_within_help_level,
        allowed_help_levels_json=[4],
        allowed_use_modes_json=[MaterialUseMode.full_solution],
    )

    assert not can_use_material_for_student_help(material, 3, {"give_final_answer": True})
    assert not can_use_material_for_student_help(material, 4, {"give_final_answer": False})
    assert can_use_material_for_student_help(material, 4, {"give_final_answer": True})


def test_raw_text_material_endpoint_stores_defaults(client) -> None:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()
    material = client.post(
        f"/api/v1/courses/{course['id']}/materials",
        json={
            "title": "Solution",
            "material_type": "solution",
            "raw_text": "Do not expose.",
        },
    ).json()

    assert material["visibility_scope"] == "professor_only"
    assert material["student_exposure_policy"] == "never_expose"
