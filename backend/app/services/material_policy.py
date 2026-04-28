"""Material policy helpers."""

from app.schemas.material import (
    MaterialCreate,
    MaterialType,
    ProfessorApprovalStatus,
    StudentExposurePolicy,
    VisibilityScope,
)


def can_use_material_for_student_help(
    material: MaterialCreate,
    help_level: int,
    control_values: dict[str, object] | None = None,
) -> bool:
    """Return whether material policy permits student-help use.

    This intentionally does not retrieve or inject material into tutor prompts.
    """
    if material.professor_approval_status != ProfessorApprovalStatus.approved:
        return False
    if material.visibility_scope not in {
        VisibilityScope.student_help_allowed,
        VisibilityScope.student_visible,
    }:
        return False
    if material.student_exposure_policy == StudentExposurePolicy.never_expose:
        return False
    if help_level not in (material.allowed_help_levels_json or []):
        return False
    if material.material_type == MaterialType.solution:
        controls = control_values or {}
        return bool(
            controls.get("give_final_answer") or controls.get("provide_full_solution")
        )
    return True
