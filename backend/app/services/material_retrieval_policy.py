"""Policy checks for using materials with OpenAI File Search."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.db.models import Material

SAFE_STUDENT_EXPOSURE_POLICIES = {
    "summarize_only",
    "can_quote_small_excerpts",
    "can_use_freely_within_help_level",
}
SAFE_VISIBILITY_SCOPES = {"student_help_allowed", "student_visible"}


@dataclass(frozen=True)
class MaterialRetrievalDecision:
    material: Material
    allowed: bool
    reason: str | None = None


class MaterialRetrievalPolicy:
    """Decide whether a material may be searched for a planned tutor use."""

    def evaluate(
        self,
        material: Material,
        *,
        applied_help_level: int,
        requested_use_modes: Iterable[str],
        material_types: Iterable[str] | None = None,
    ) -> MaterialRetrievalDecision:
        requested_modes = {str(mode) for mode in requested_use_modes}
        allowed_types = {str(item) for item in material_types or []}
        material_type = str(material.material_type)

        if material.deleted_at is not None:
            return self._blocked(material, "material is soft-deleted")
        if allowed_types and material_type not in allowed_types:
            return self._blocked(material, f"material_type={material_type} not requested")
        if material.student_exposure_policy == "never_expose":
            return self._blocked(material, "student_exposure_policy=never_expose")
        if material.student_exposure_policy not in SAFE_STUDENT_EXPOSURE_POLICIES:
            return self._blocked(
                material,
                f"student_exposure_policy={material.student_exposure_policy}",
            )
        if material.visibility_scope not in SAFE_VISIBILITY_SCOPES:
            return self._blocked(material, f"visibility_scope={material.visibility_scope}")
        if not material.retrieval_enabled:
            return self._blocked(material, "retrieval_enabled=false")
        if material.professor_approval_status != "approved":
            return self._blocked(
                material,
                f"professor_approval_status={material.professor_approval_status}",
            )
        if applied_help_level not in (material.allowed_help_levels_json or []):
            return self._blocked(material, f"help_level={applied_help_level} not allowed")

        allowed_modes = {str(mode) for mode in material.allowed_use_modes_json or []}
        if not requested_modes.intersection(allowed_modes):
            return self._blocked(material, "requested use mode not allowed")

        if material_type == "solution" and "full_solution" not in requested_modes:
            return self._blocked(material, "solutions require full_solution use mode")
        if material_type == "rubric" and "policy_reference" not in requested_modes:
            return self._blocked(material, "rubrics are policy-only and not student-help context")

        return MaterialRetrievalDecision(material=material, allowed=True)

    def filter_materials(
        self,
        materials: Iterable[Material],
        *,
        applied_help_level: int,
        requested_use_modes: Iterable[str],
        material_types: Iterable[str] | None = None,
    ) -> tuple[list[Material], list[MaterialRetrievalDecision]]:
        allowed: list[Material] = []
        blocked: list[MaterialRetrievalDecision] = []
        for material in materials:
            decision = self.evaluate(
                material,
                applied_help_level=applied_help_level,
                requested_use_modes=requested_use_modes,
                material_types=material_types,
            )
            if decision.allowed:
                allowed.append(material)
            else:
                blocked.append(decision)
        return allowed, blocked

    @staticmethod
    def use_modes_for_help_level(applied_help_level: int) -> list[str]:
        return {
            1: ["concept_background"],
            2: ["strategy_hint"],
            3: ["guided_step"],
            4: ["full_teaching"],
        }[applied_help_level]

    @staticmethod
    def material_types_for_help_level(applied_help_level: int) -> list[str]:
        if applied_help_level == 1:
            return ["lecture_notes"]
        if applied_help_level in {2, 3}:
            return ["lecture_notes", "approved_example"]
        return ["lecture_notes", "approved_example"]

    @staticmethod
    def _blocked(material: Material, reason: str) -> MaterialRetrievalDecision:
        return MaterialRetrievalDecision(material=material, allowed=False, reason=reason)
