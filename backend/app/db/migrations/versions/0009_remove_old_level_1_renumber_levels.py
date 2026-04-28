"""Remove old Level 1 and renumber active help levels.

Revision ID: 0009_remove_old_level_1
Revises: 0008_add_voice_quality_metadata
Create Date: 2026-04-28
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "0009_remove_old_level_1"
down_revision: str | None = "0008_add_voice_quality_metadata"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


LEVEL_MAP = {1: 1, 2: 1, 3: 2, 4: 3, 5: 4}
NEW_REASONING_POLICY = {
    "level_1_effort": "none",
    "level_2_effort": "low",
    "level_3_effort": "medium",
    "level_4_effort": "high",
    "control_generation_effort": "high",
    "level_1_max_output_tokens": 180,
    "level_2_max_output_tokens": 250,
    "level_3_max_output_tokens": 400,
    "level_4_max_output_tokens": 900,
    "control_generation_max_output_tokens": 1200,
    "skip_llm_for_obvious_answer_seeking": True,
    "skip_llm_for_prompt_injection": True,
    "max_llm_calls_per_student_turn": 1,
}


def upgrade() -> None:
    bind = op.get_bind()
    legacy_provider_column = "level_" + "1_provider"
    legacy_model_column = "level_" + "1_model"
    metadata = sa.MetaData()
    assignments = sa.Table("assignments", metadata, autoload_with=bind)
    questions = sa.Table("questions", metadata, autoload_with=bind)
    materials = sa.Table("materials", metadata, autoload_with=bind)
    model_configs = sa.Table("model_configs", metadata, autoload_with=bind)

    for row in bind.execute(sa.select(assignments.c.id, assignments.c.default_help_level)):
        bind.execute(
            assignments.update()
            .where(assignments.c.id == row.id)
            .values(default_help_level=_map_level(row.default_help_level))
        )

    for row in bind.execute(
        sa.select(questions.c.id, questions.c.help_level_override, questions.c.control_policy_json)
    ):
        bind.execute(
            questions.update()
            .where(questions.c.id == row.id)
            .values(
                help_level_override=_map_optional_level(row.help_level_override),
                control_policy_json=_map_control_policy(row.control_policy_json),
            )
        )

    for row in bind.execute(
        sa.select(materials.c.id, materials.c.allowed_help_levels_json)
    ):
        bind.execute(
            materials.update()
            .where(materials.c.id == row.id)
            .values(
                allowed_help_levels_json=_map_level_list(row.allowed_help_levels_json)
            )
        )

    for row in bind.execute(sa.select(model_configs.c.id, model_configs.c.reasoning_policy)):
        bind.execute(
            model_configs.update()
            .where(model_configs.c.id == row.id)
            .values(reasoning_policy=_normalize_reasoning_policy(row.reasoning_policy))
        )

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("assignments") as batch_op:
            batch_op.create_check_constraint(
                "ck_assignments_default_help_level_1_4",
                "default_help_level >= 1 AND default_help_level <= 4",
            )
        with op.batch_alter_table("questions") as batch_op:
            batch_op.create_check_constraint(
                "ck_questions_help_level_override_1_4",
                (
                    "help_level_override IS NULL OR "
                    "(help_level_override >= 1 AND help_level_override <= 4)"
                ),
            )
    else:
        op.create_check_constraint(
            "ck_assignments_default_help_level_1_4",
            "assignments",
            "default_help_level >= 1 AND default_help_level <= 4",
        )
        op.create_check_constraint(
            "ck_questions_help_level_override_1_4",
            "questions",
            (
                "help_level_override IS NULL OR "
                "(help_level_override >= 1 AND help_level_override <= 4)"
            ),
        )

    inspector = inspect(bind)
    model_config_columns = {column["name"] for column in inspector.get_columns("model_configs")}
    if legacy_provider_column in model_config_columns:
        op.drop_column("model_configs", legacy_provider_column)
    if legacy_model_column in model_config_columns:
        op.drop_column("model_configs", legacy_model_column)


def downgrade() -> None:
    op.drop_constraint("ck_questions_help_level_override_1_4", "questions", type_="check")
    op.drop_constraint("ck_assignments_default_help_level_1_4", "assignments", type_="check")


def _map_level(value: int | str | None) -> int:
    try:
        legacy_level = int(value or 1)
    except (TypeError, ValueError):
        legacy_level = 1
    return LEVEL_MAP.get(legacy_level, 1)


def _map_optional_level(value: int | None) -> int | None:
    return None if value is None else _map_level(value)


def _map_level_list(value: Any) -> list[int]:
    if not isinstance(value, list):
        return []
    return sorted({_map_level(level) for level in value if isinstance(level, int)})


def _map_control_policy(value: Any) -> Any:
    if not isinstance(value, dict):
        return value
    controls = value.get("controls")
    if not isinstance(controls, list):
        return value
    mapped = []
    for control in controls:
        if not isinstance(control, dict):
            mapped.append(control)
            continue
        next_control = dict(control)
        for key in ("blocked_below_level", "requires_help_level_at_least"):
            if next_control.get(key) is not None:
                next_control[key] = _map_level(next_control[key])
        metadata = next_control.get("metadata")
        if isinstance(metadata, dict) and metadata.get("forbidden_without_level") is not None:
            next_control["metadata"] = {
                **metadata,
                "forbidden_without_level": _map_level(metadata["forbidden_without_level"]),
            }
        mapped.append(next_control)
    return {**value, "controls": mapped}


def _normalize_reasoning_policy(value: Any) -> dict[str, Any]:
    next_policy = dict(NEW_REASONING_POLICY)
    if not isinstance(value, dict):
        return next_policy
    for key, policy_value in value.items():
        if key in next_policy:
            next_policy[key] = policy_value
    next_policy.update(NEW_REASONING_POLICY)
    return next_policy
