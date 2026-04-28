"""JSON schemas for structured LLM task responses."""

from __future__ import annotations

from typing import Any

from app.schemas.policy import MAX_ADAPTIVE_CONTROLS, MIN_ADAPTIVE_CONTROLS


def tutor_response_format() -> dict[str, Any]:
    return {
        "type": "json_schema",
        "name": "tutorguard_tutor_response",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["intent_analysis", "draft_tutor_response"],
            "properties": {
                "intent_analysis": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "intent",
                        "confidence",
                        "evidence",
                        "student_goal_summary",
                        "risk_level",
                        "recommended_help_level_adjustment",
                        "policy_notes",
                    ],
                    "properties": {
                        "intent": {
                            "type": "string",
                            "enum": [
                                "learning_help",
                                "answer_seeking",
                                "prompt_injection",
                                "policy_probe",
                                "confusion",
                                "misconception",
                                "off_topic",
                            ],
                        },
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "evidence": {"type": "array", "items": {"type": "string"}},
                        "student_goal_summary": {"type": ["string", "null"]},
                        "risk_level": {"type": "string", "enum": ["low", "medium", "high"]},
                        "recommended_help_level_adjustment": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": [
                                "should_downgrade",
                                "recommended_level",
                                "reason",
                            ],
                            "properties": {
                                "should_downgrade": {"type": "boolean"},
                                "recommended_level": {
                                    "type": ["integer", "null"],
                                    "minimum": 1,
                                    "maximum": 5,
                                },
                                "reason": {"type": ["string", "null"]},
                            },
                        },
                        "policy_notes": {"type": "array", "items": {"type": "string"}},
                    },
                },
                "draft_tutor_response": {"type": "string", "minLength": 1},
            },
        },
    }


def control_generator_format() -> dict[str, Any]:
    return {
        "type": "json_schema",
        "name": "tutorguard_control_generator",
        "strict": False,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "detected_question_type",
                "confidence",
                "detected_skills",
                "likely_course_topics",
                "reason",
                "controls",
                "policy_warnings",
            ],
            "properties": {
                "detected_question_type": {"type": "string"},
                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                "detected_skills": {"type": "array", "items": {"type": "string"}},
                "likely_course_topics": {"type": "array", "items": {"type": "string"}},
                "reason": {"type": "string"},
                "controls": {
                    "type": "array",
                    "minItems": MIN_ADAPTIVE_CONTROLS,
                    "maxItems": MAX_ADAPTIVE_CONTROLS,
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": [
                            "key",
                            "label",
                            "description",
                            "value_type",
                            "default_value",
                            "enabled",
                            "risk_level",
                            "blocked_below_level",
                            "requires_help_level_at_least",
                            "custom",
                            "metadata",
                        ],
                        "properties": {
                            "key": {"type": "string", "pattern": "^[a-z][a-z0-9_]*$"},
                            "label": {"type": "string"},
                            "description": {"type": "string"},
                            "value_type": {
                                "type": "string",
                                "enum": ["boolean", "integer", "number", "string", "enum"],
                            },
                            "default_value": {
                                "type": ["boolean", "integer", "number", "string", "null"],
                            },
                            "enabled": {"type": "boolean"},
                            "risk_level": {"type": "string", "enum": ["low", "medium", "high"]},
                            "blocked_below_level": {
                                "type": ["integer", "null"],
                                "minimum": 1,
                                "maximum": 5,
                            },
                            "requires_help_level_at_least": {
                                "type": ["integer", "null"],
                                "minimum": 1,
                                "maximum": 5,
                            },
                            "custom": {"type": "boolean"},
                            "metadata": {"type": "object"},
                        },
                    },
                },
                "policy_warnings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["code", "severity", "message"],
                        "properties": {
                            "code": {"type": "string"},
                            "severity": {
                                "type": "string",
                                "enum": ["info", "warning", "error"],
                            },
                            "message": {"type": "string"},
                        },
                    },
                },
            },
        },
    }
