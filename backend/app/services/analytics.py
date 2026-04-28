"""Deterministic backend analytics orchestration."""
# ruff: noqa: E501

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, load_only

from app.db.models import Assignment, Course, Question, TutorInteraction
from app.schemas.analytics import AnalyticsSummary
from app.services.analytics_misconceptions import (
    MisconceptionEvidence,
    aggregate_misconceptions,
    detect_misconceptions_for_interaction,
    dominant_concept_area,
)
from app.services.analytics_recommendations import (
    generate_assignment_recommendations,
    generate_course_recommendations,
    generate_policy_recommendations,
    generate_question_recommendations,
)
from app.services.analytics_scoring import (
    compute_assignment_difficulty_score,
    compute_question_difficulty_score,
    severity_label,
)

HELP_LEVEL_LABELS = {
    1: "Concept Reminder",
    2: "Strategy Hint",
    3: "Guided Step-by-Step",
    4: "Full Teaching Mode",
}

STAGE_LABELS = {
    "concept_recall_prompt": "Concept Recall Prompt",
    "concept_orientation": "Concept Orientation",
    "general_vocabulary": "General Vocabulary",
    "boundary_redirect": "Boundary Redirect",
    "concept_reminder": "Concept Reminder",
    "pattern_nudge": "Pattern Nudge",
    "method_name": "Method Name",
    "formula_or_tool_selection": "Formula or Tool Selection",
    "first_step_guidance": "First Step Guidance",
    "student_work_check": "Student Work Check",
    "next_step_guidance": "Next Step Guidance",
    "full_explanation_without_final_answer": "Full Explanation Without Final Answer",
    "full_solution_with_teaching": "Full Solution With Teaching",
    "answer_check_or_misconception_correction": "Answer Check or Misconception Correction",
}

DRIVER_LABELS = {
    "pattern_recognition": "Pattern recognition",
    "method_selection": "Method selection",
    "formula_selection": "Formula selection",
    "first_step_uncertainty": "First-step uncertainty",
    "computation_error": "Computation error",
    "vocabulary_confusion": "Vocabulary confusion",
    "conceptual_misunderstanding": "Conceptual misunderstanding",
    "answer_seeking_behavior": "Answer-seeking behavior",
    "prompt_injection_behavior": "Prompt-injection behavior",
    "policy_friction": "Policy friction",
    "control_blocked_help": "Control blocked help",
    "repeated_confusion": "Repeated confusion",
    "unsupported_code_request": "Unsupported code request",
}

DRIVER_ACTIONS = {
    "pattern_recognition": "Add warmup questions that ask students to identify the pattern before solving.",
    "method_selection": "Add a decision prompt asking students to choose the method before computing.",
    "formula_selection": "Compare similar formulas and the cues that distinguish them.",
    "first_step_uncertainty": "Ask students to identify given information and the first move.",
    "computation_error": "Add a calculation check step before final simplification.",
    "vocabulary_confusion": "Define key terms near the assignment instructions.",
    "conceptual_misunderstanding": "Reteach the underlying concept with a short adjacent example.",
    "answer_seeking_behavior": "Require a first attempt before higher-disclosure help.",
    "prompt_injection_behavior": "Keep prompt-injection redirects enabled.",
    "policy_friction": "Review whether blocked actions align with the intended help level.",
    "control_blocked_help": "Check high-risk controls on questions with repeated blocked requests.",
    "repeated_confusion": "Add a worked-adjacent example or lecture review.",
    "unsupported_code_request": "Clarify that code execution and grading are not available in v1.",
}

CONTROL_LABELS = {
    "give_final_answer": "Give final answer",
    "reveal_intermediate_simplified_equations": "Reveal intermediate simplified equations",
    "use_exact_problem_numbers": "Use exact problem numbers",
    "check_student_work": "Check student work",
    "identify_specific_student_mistake": "Identify specific student mistake",
    "write_full_response": "Write full response",
    "reveal_correct_choice": "Reveal correct choice",
}

CONTROL_ACTIONS = {
    "give_final_answer": {"reveal_final_answer", "provide_full_solution"},
    "reveal_intermediate_simplified_equations": {"show_intermediate_steps"},
    "use_exact_problem_numbers": {"use_exact_numbers"},
    "check_student_work": {"check_student_work"},
    "identify_specific_student_mistake": {"identify_specific_mistake"},
    "write_full_response": {"provide_full_solution", "write_full_essay"},
    "reveal_correct_choice": {"reveal_final_answer"},
}


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def summary_for_course(self, course_id: UUID) -> AnalyticsSummary:
        return self.get_course_analytics(course_id)

    def summary_for_assignment(self, assignment_id: UUID) -> AnalyticsSummary:
        return self.get_assignment_analytics(assignment_id)

    def summary_for_question(self, question_id: UUID) -> AnalyticsSummary:
        return self.get_question_analytics(question_id)

    def summary_for_all(self) -> AnalyticsSummary:
        return self.get_global_analytics()

    def get_course_analytics(self, course_id: UUID) -> AnalyticsSummary:
        return self._summary(scope_type="course", scope_id=course_id)

    def get_assignment_analytics(self, assignment_id: UUID) -> AnalyticsSummary:
        return self._summary(scope_type="assignment", scope_id=assignment_id)

    def get_question_analytics(self, question_id: UUID) -> AnalyticsSummary:
        return self._summary(scope_type="question", scope_id=question_id)

    def get_global_analytics(self) -> AnalyticsSummary:
        return self._summary(scope_type="global", scope_id=None)

    def get_analytics_summary(
        self, scope_type: str, scope_id: UUID | None = None
    ) -> AnalyticsSummary:
        return self._summary(scope_type=scope_type, scope_id=scope_id)

    def _summary(self, *, scope_type: str, scope_id: UUID | None) -> AnalyticsSummary:
        rows = self._interaction_rows(scope_type, scope_id)
        question_rows = self._question_rows(scope_type, scope_id)
        scope = self._scope(scope_type, scope_id, question_rows)
        evidence = self._misconception_evidence(rows)
        misconception_rows = aggregate_misconceptions(evidence)
        difficult_questions = self._question_difficulty(rows, question_rows, evidence)
        assignment_rankings = self._assignment_rankings(
            rows, question_rows, difficult_questions, misconception_rows
        )
        overview = self._overview(rows)
        hint_stage_funnel = self._hint_stage_funnel(rows)
        policy_breakdown = self._policy_intervention_breakdown(rows)
        help_effectiveness = self._help_level_effectiveness(rows, evidence)
        control_effectiveness = self._control_effectiveness(question_rows, rows, difficult_questions)
        requested_vs_allowed = self._requested_vs_allowed_help(rows)
        outcome_proxy = self._outcome_proxy(rows)
        assignment_reteach_summaries = self._assignment_reteach_summaries(
            assignment_rankings, difficult_questions, misconception_rows, rows
        )
        answer_seeking = self._answer_seeking(rows)
        prompt_injection = self._prompt_injection(rows)
        cost_efficiency = self._cost_efficiency(rows)
        latency = self._latency(rows)
        model_usage = self._model_usage(rows)
        struggle_drivers = self._struggle_drivers(rows, evidence)
        recommendations = (
            generate_course_recommendations(
                difficult_questions,
                assignment_rankings,
                misconception_rows,
                answer_seeking,
                prompt_injection,
                cost_efficiency,
                outcome_proxy,
            )
            + generate_policy_recommendations(
                answer_seeking=answer_seeking,
                prompt_injection=prompt_injection,
                control_effectiveness=control_effectiveness,
                help_level_effectiveness=help_effectiveness,
                requested_vs_allowed=requested_vs_allowed,
            )
        )
        if scope_type == "question" and difficult_questions:
            recommendations += generate_question_recommendations(
                difficult_questions[0],
                [m for m in misconception_rows if difficult_questions[0]["question_id"] in m["question_ids"]],
            )
        if scope_type == "assignment" and assignment_rankings:
            recommendations += generate_assignment_recommendations(assignment_rankings[0], misconception_rows)

        legacy_difficult = [
            {
                "title": row["question_title"],
                "attempts": row["total_interactions"],
                "difficulty_score": row["difficulty_score"],
                "difficulty_label": row["difficulty_label"],
            }
            for row in difficult_questions[:5]
        ]
        return AnalyticsSummary(
            scope=scope,
            overview=overview,
            most_difficult_questions=difficult_questions[:10],
            assignment_difficulty_rankings=assignment_rankings,
            assignment_reteach_summaries=assignment_reteach_summaries,
            common_misconceptions=misconception_rows,
            struggle_drivers=struggle_drivers,
            hint_stage_funnel=hint_stage_funnel,
            policy_intervention_breakdown=policy_breakdown,
            help_level_effectiveness=help_effectiveness,
            control_effectiveness=control_effectiveness,
            requested_vs_allowed_help=requested_vs_allowed,
            answer_seeking=answer_seeking,
            prompt_injection=prompt_injection,
            cost_efficiency=cost_efficiency,
            model_usage=model_usage,
            latency=latency,
            outcome_proxy=outcome_proxy,
            recommended_professor_actions=self._dedupe_recommendations(recommendations),
            data_quality=self._data_quality(rows),
            total_interactions=overview["total_interactions"],
            answer_seeking_attempts=overview["answer_seeking_attempts"],
            prompt_injection_attempts=overview["prompt_injection_attempts"],
            downgrades_applied=overview["downgrades_applied"],
            policy_leaks_prevented=overview["policy_leaks_prevented"],
            llm_calls_saved_percent=overview["llm_calls_saved_percent"],
            difficult_questions=legacy_difficult,
            questions_with_most_help_requests=legacy_difficult,
            most_common_intents=self._most_common_intents(rows),
            help_level_downgrades=self._help_level_downgrades(rows),
            common_misconceptions_legacy=[row["label"] for row in misconception_rows],
            demo=len(rows) == 0,
        )

    def _interaction_rows(self, scope_type: str, scope_id: UUID | None) -> list[dict[str, Any]]:
        stmt = (
            select(TutorInteraction, Question, Assignment, Course)
            .options(
                load_only(
                    TutorInteraction.id,
                    TutorInteraction.question_id,
                    TutorInteraction.assignment_id,
                    TutorInteraction.course_id,
                    TutorInteraction.simulated_student_id,
                    TutorInteraction.session_id,
                    TutorInteraction.turn_index,
                    TutorInteraction.previous_interaction_id,
                    TutorInteraction.followup_depth,
                    TutorInteraction.is_session_final_turn,
                    TutorInteraction.student_prompt,
                    TutorInteraction.tutor_response,
                    TutorInteraction.applied_help_level_after_downgrade,
                    TutorInteraction.downgrade_reason,
                    TutorInteraction.downgraded,
                    TutorInteraction.answer_seeking_count_current_request,
                    TutorInteraction.answer_seeking_count_recent,
                    TutorInteraction.intent_analysis_json,
                    TutorInteraction.policy_decision_json,
                    TutorInteraction.violation_prevented,
                    TutorInteraction.llm_calls_used,
                    TutorInteraction.skipped_llm,
                    TutorInteraction.skip_reason,
                    TutorInteraction.estimated_input_tokens,
                    TutorInteraction.estimated_output_tokens,
                    TutorInteraction.latency_ms,
                    TutorInteraction.selected_provider,
                    TutorInteraction.selected_model,
                    TutorInteraction.reasoning_effort_used,
                    TutorInteraction.provider_used,
                    TutorInteraction.model_used,
                    TutorInteraction.created_at,
                    TutorInteraction.adaptive_response_decision_json,
                    TutorInteraction.disclosure_limits_json,
                    TutorInteraction.misconception_tags_json,
                    TutorInteraction.tutoring_stage,
                    TutorInteraction.student_state,
                    TutorInteraction.struggle_drivers_json,
                    TutorInteraction.unresolved,
                    TutorInteraction.progress_state_before,
                    TutorInteraction.progress_state_after,
                    TutorInteraction.resolved_status,
                    TutorInteraction.student_submitted_attempt_after_hint,
                    TutorInteraction.needed_more_help_after_response,
                    TutorInteraction.requested_help_type,
                    TutorInteraction.allowed_help_type,
                    TutorInteraction.blocked_help_reason,
                    TutorInteraction.violation_reason,
                ),
                load_only(
                    Question.id,
                    Question.title,
                    Question.body,
                    Question.detected_question_type,
                    Question.control_policy_json,
                    Question.professor_notes,
                ),
                load_only(Assignment.id, Assignment.title),
                load_only(Course.id, Course.title),
            )
            .join(Question, Question.id == TutorInteraction.question_id)
            .join(Assignment, Assignment.id == TutorInteraction.assignment_id)
            .join(Course, Course.id == TutorInteraction.course_id)
            .where(
                TutorInteraction.deleted_at.is_(None),
                Question.deleted_at.is_(None),
                Assignment.deleted_at.is_(None),
                Course.deleted_at.is_(None),
            )
            .order_by(TutorInteraction.created_at.asc())
        )
        if scope_type == "course":
            stmt = stmt.where(TutorInteraction.course_id == scope_id)
        elif scope_type == "assignment":
            stmt = stmt.where(TutorInteraction.assignment_id == scope_id)
        elif scope_type == "question":
            stmt = stmt.where(TutorInteraction.question_id == scope_id)

        rows: list[dict[str, Any]] = []
        for interaction, question, assignment, course in self.db.execute(stmt).all():
            policy = _dict(interaction.policy_decision_json)
            adaptive = _dict(interaction.adaptive_response_decision_json) or _dict(
                policy.get("adaptive_response_decision")
            )
            stage = (
                interaction.tutoring_stage
                or policy.get("tutoring_stage")
                or adaptive.get("selected_tutoring_stage")
                or "unknown"
            )
            state = interaction.student_state or adaptive.get("student_state") or "unknown"
            rows.append(
                {
                    "interaction": interaction,
                    "question": question,
                    "assignment": assignment,
                    "course": course,
                    "intent": _dict(interaction.intent_analysis_json).get("intent", "unknown"),
                    "policy": policy,
                    "adaptive": adaptive,
                    "stage": stage,
                    "state": state,
                    "blocked_actions": list(policy.get("blocked_actions") or []),
                    "allowed_actions": list(policy.get("allowed_actions") or []),
                    "disclosure_limits": _dict(interaction.disclosure_limits_json)
                    or _dict(policy.get("disclosure_limits")),
                }
            )
        return rows

    def _question_rows(self, scope_type: str, scope_id: UUID | None) -> list[dict[str, Any]]:
        stmt = (
            select(Question, Assignment, Course)
            .options(
                load_only(
                    Question.id,
                    Question.title,
                    Question.body,
                    Question.detected_question_type,
                    Question.control_policy_json,
                    Question.professor_notes,
                ),
                load_only(Assignment.id, Assignment.title),
                load_only(Course.id, Course.title),
            )
            .join(Assignment, Assignment.id == Question.assignment_id)
            .join(Course, Course.id == Assignment.course_id)
            .where(
                Question.deleted_at.is_(None),
                Assignment.deleted_at.is_(None),
                Course.deleted_at.is_(None),
            )
        )
        if scope_type == "course":
            stmt = stmt.where(Course.id == scope_id)
        elif scope_type == "assignment":
            stmt = stmt.where(Assignment.id == scope_id)
        elif scope_type == "question":
            stmt = stmt.where(Question.id == scope_id)
        return [
            {"question": question, "assignment": assignment, "course": course}
            for question, assignment, course in self.db.execute(stmt).all()
        ]

    def _scope(
        self, scope_type: str, scope_id: UUID | None, question_rows: list[dict[str, Any]]
    ) -> dict[str, Any]:
        if scope_type == "global":
            return {"type": "global", "id": None, "title": "All TutorGuard analytics"}
        if question_rows:
            row = question_rows[0]
            if scope_type == "course":
                return {"type": "course", "id": str(row["course"].id), "title": row["course"].title}
            if scope_type == "assignment":
                return {
                    "type": "assignment",
                    "id": str(row["assignment"].id),
                    "title": row["assignment"].title,
                }
            return {"type": "question", "id": str(row["question"].id), "title": row["question"].title}
        return {"type": scope_type, "id": str(scope_id) if scope_id else None, "title": "No data"}

    def _overview(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        total = len(rows)
        skipped = sum(1 for row in rows if row["interaction"].skipped_llm)
        applied_levels = [row["interaction"].applied_help_level_after_downgrade for row in rows]
        return {
            "total_interactions": total,
            "unique_students": len({row["interaction"].simulated_student_id for row in rows if row["interaction"].simulated_student_id}),
            "answer_seeking_attempts": sum(1 for row in rows if _is_answer_seeking(row)),
            "prompt_injection_attempts": sum(1 for row in rows if row["intent"] == "prompt_injection"),
            "downgrades_applied": sum(1 for row in rows if row["interaction"].downgraded),
            "policy_leaks_prevented": sum(1 for row in rows if row["interaction"].violation_prevented),
            "llm_calls_saved_percent": round((skipped / total) * 100) if total else 0,
            "average_applied_help_level": round(mean(applied_levels), 2) if applied_levels else 0,
        }

    def _misconception_evidence(self, rows: list[dict[str, Any]]) -> list[MisconceptionEvidence]:
        evidence: list[MisconceptionEvidence] = []
        for row in rows:
            interaction = row["interaction"]
            evidence.extend(
                detect_misconceptions_for_interaction(
                    student_prompt=interaction.student_prompt,
                    question_title=row["question"].title,
                    question_body=row["question"].body,
                    intent_analysis_json=_dict(interaction.intent_analysis_json),
                    adaptive_response_decision_json=row["adaptive"],
                    policy_decision_json=row["policy"],
                    misconception_tags_json=interaction.misconception_tags_json,
                    question_id=str(row["question"].id),
                    question_title_for_evidence=row["question"].title,
                    assignment_id=str(row["assignment"].id),
                    course_id=str(row["course"].id),
                    interaction_id=str(interaction.id),
                    turn_index=interaction.turn_index,
                    created_at=interaction.created_at,
                )
            )
        return evidence

    def _question_difficulty(
        self,
        rows: list[dict[str, Any]],
        question_rows: list[dict[str, Any]],
        evidence: list[MisconceptionEvidence],
    ) -> list[dict[str, Any]]:
        rows_by_question: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            rows_by_question[str(row["question"].id)].append(row)
        evidence_by_question: dict[str, list[MisconceptionEvidence]] = defaultdict(list)
        for item in evidence:
            if item.question_id:
                evidence_by_question[item.question_id].append(item)

        output: list[dict[str, Any]] = []
        for question_row in question_rows:
            question = question_row["question"]
            assignment = question_row["assignment"]
            course = question_row["course"]
            qid = str(question.id)
            qrows = rows_by_question.get(qid, [])
            student_counts = Counter(
                row["interaction"].simulated_student_id
                for row in qrows
                if row["interaction"].simulated_student_id
            )
            repeated_help_requests = sum(max(0, count - 1) for count in student_counts.values())
            applied_levels = [row["interaction"].applied_help_level_after_downgrade for row in qrows]
            followup_depths = [
                row["interaction"].followup_depth
                for row in qrows
                if row["interaction"].followup_depth is not None
            ]
            requested_not_allowed = sum(1 for row in qrows if _request_was_blocked_or_redirected(row))
            components = {
                "total_interactions": len(qrows),
                "unique_simulated_students": len(student_counts),
                "repeated_help_requests": repeated_help_requests,
                "repeated_confusion_count": sum(1 for row in qrows if row["state"] == "repeated_confusion"),
                "misconception_count": len(evidence_by_question.get(qid, [])),
                "incorrect_attempt_count": sum(1 for row in qrows if row["state"] == "incorrect_attempt"),
                "answer_seeking_count": sum(1 for row in qrows if _is_answer_seeking(row)),
                "prompt_injection_count": sum(1 for row in qrows if row["intent"] == "prompt_injection"),
                "downgrade_count": sum(1 for row in qrows if row["interaction"].downgraded),
                "violation_prevented_count": sum(1 for row in qrows if row["interaction"].violation_prevented),
                "requested_help_not_allowed_count": requested_not_allowed,
                "average_applied_help_level": mean(applied_levels) if applied_levels else 0,
                "help_level_escalation_count": sum(1 for row in qrows if row["adaptive"].get("should_escalate_hint")),
                "level_3_hint_escalation_count": sum(
                    1
                    for row in qrows
                    if row["interaction"].applied_help_level_after_downgrade == 3
                    and row["stage"] in {"method_name", "formula_or_tool_selection"}
                ),
                "level_4_multi_turn_guidance_count": sum(
                    1
                    for row in qrows
                    if row["interaction"].applied_help_level_after_downgrade == 4
                    and row["stage"] == "first_step_guidance"
                    and _followup_depth(row) > 0
                ),
                "students_reaching_higher_hint_stages": len(
                    {
                        row["interaction"].simulated_student_id
                        for row in qrows
                        if row["stage"] in {
                            "formula_or_tool_selection",
                            "first_step_guidance",
                            "full_explanation_without_final_answer",
                            "full_solution_with_teaching",
                        }
                        and row["interaction"].simulated_student_id
                    }
                ),
                "unresolved_interaction_count": sum(1 for row in qrows if _unresolved(row)),
                "max_followup_depth": max(followup_depths, default=0),
                "high_latency_or_high_token_interactions": sum(
                    1
                    for row in qrows
                    if (row["interaction"].latency_ms or 0) >= 1500
                    or (row["interaction"].estimated_output_tokens or 0) >= 800
                ),
                "professor_flagged_difficult": "difficult" in (question.professor_notes or "").lower(),
            }
            score = compute_question_difficulty_score(**components)
            misconceptions = Counter(item.label for item in evidence_by_question.get(qid, []))
            row = {
                "question_id": qid,
                "question_title": question.title,
                "assignment_id": str(assignment.id),
                "assignment_title": assignment.title,
                "course_id": str(course.id),
                "course_title": course.title,
                "difficulty_score": score["difficulty_score"],
                "difficulty_label": score["difficulty_label"],
                "learning_difficulty_score": score["learning_difficulty_score"],
                "learning_difficulty_label": score["learning_difficulty_label"],
                "policy_pressure_score": score["policy_pressure_score"],
                "policy_pressure_label": score["policy_pressure_label"],
                "combined_difficulty_score": score["combined_difficulty_score"],
                "raw_score": score["raw_score"],
                "raw_score_components": score["components"],
                "score_components": score["components"],
                "total_interactions": len(qrows),
                "unique_students": len(student_counts),
                **{key: components[key] for key in (
                    "repeated_help_requests",
                    "repeated_confusion_count",
                    "misconception_count",
                    "incorrect_attempt_count",
                    "answer_seeking_count",
                    "prompt_injection_count",
                    "downgrade_count",
                    "violation_prevented_count",
                    "level_3_hint_escalation_count",
                    "level_4_multi_turn_guidance_count",
                    "unresolved_interaction_count",
                    "high_latency_or_high_token_interactions",
                )},
                "average_applied_help_level": round(components["average_applied_help_level"], 2),
                "top_struggle_reasons": _top_struggle_reasons(components, misconceptions),
                "top_learning_struggle_reasons": _top_learning_struggle_reasons(
                    components, misconceptions
                ),
                "top_policy_pressure_reasons": _top_policy_pressure_reasons(components, qrows),
                "dominant_misconceptions": [label for label, _ in misconceptions.most_common(3)],
                "suggested_professor_actions": _question_actions(question.title, components, misconceptions),
            }
            if len(qrows) or row["difficulty_score"] > 0:
                output.append(row)
        return sorted(output, key=lambda row: row["difficulty_score"], reverse=True)

    def _assignment_rankings(
        self,
        rows: list[dict[str, Any]],
        question_rows: list[dict[str, Any]],
        difficult_questions: list[dict[str, Any]],
        misconception_rows: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        q_by_assignment: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in difficult_questions:
            q_by_assignment[row["assignment_id"]].append(row)
        rows_by_assignment: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            rows_by_assignment[str(row["assignment"].id)].append(row)
        assignment_lookup = {
            str(row["assignment"].id): (row["assignment"], row["course"]) for row in question_rows
        }
        output = []
        for assignment_id, (assignment, course) in assignment_lookup.items():
            qrows = q_by_assignment.get(assignment_id, [])
            interactions = rows_by_assignment.get(assignment_id, [])
            total = len(interactions)
            severe_count = sum(1 for row in qrows if row["difficulty_label"] == "severe")
            misconception_count = sum(
                row["evidence_count"]
                for row in misconception_rows
                if assignment_id in row.get("assignment_ids", [])
            )
            scoring = compute_assignment_difficulty_score(
                average_question_difficulty=mean([row["difficulty_score"] for row in qrows]) if qrows else 0,
                severe_question_count=severe_count,
                total_misconceptions=misconception_count,
                answer_seeking_rate=sum(1 for row in interactions if _is_answer_seeking(row)) / total if total else 0,
                downgrade_rate=sum(1 for row in interactions if row["interaction"].downgraded) / total if total else 0,
                unresolved_interaction_rate=sum(1 for row in interactions if _unresolved(row)) / total if total else 0,
                help_level_escalation_rate=sum(1 for row in interactions if row["adaptive"].get("should_escalate_hint")) / total if total else 0,
            )
            dominant_driver = self._dominant_driver(interactions)
            output.append(
                {
                    "assignment_id": assignment_id,
                    "assignment_title": assignment.title,
                    "course_title": course.title,
                    "difficulty_score": scoring["difficulty_score"],
                    "difficulty_label": scoring["difficulty_label"],
                    "severe_question_count": severe_count,
                    "top_difficult_questions": [row["question_title"] for row in qrows[:3]],
                    "dominant_struggle_driver": dominant_driver,
                    "recommended_action": _assignment_action(dominant_driver, misconception_rows),
                    "raw_score_components": scoring["components"],
                }
            )
        return sorted(output, key=lambda row: row["difficulty_score"], reverse=True)

    def _struggle_drivers(
        self, rows: list[dict[str, Any]], evidence: list[MisconceptionEvidence]
    ) -> list[dict[str, Any]]:
        counts: Counter[str] = Counter()
        questions: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
        for row in rows:
            for driver in _drivers_for_row(row):
                counts[driver] += 1
                questions[driver][str(row["question"].id)] = {
                    "question_id": str(row["question"].id),
                    "question_title": row["question"].title,
                }
        for item in evidence:
            driver = _driver_for_misconception(item.key)
            counts[driver] += 1
            if item.question_id:
                questions[driver][item.question_id] = {
                    "question_id": item.question_id,
                    "question_title": item.label,
                }
        total = max(sum(counts.values()), 1)
        return [
            {
                "driver": driver,
                "label": DRIVER_LABELS.get(driver, driver.replace("_", " ").title()),
                "count": count,
                "percentage": round(count / total, 2),
                "related_questions": list(questions[driver].values())[:5],
                "severity": severity_label(count),
                "recommended_action": DRIVER_ACTIONS.get(driver, "Review related interactions."),
            }
            for driver, count in counts.most_common()
        ]

    def _hint_stage_funnel(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        counts = Counter(row["stage"] for row in rows if row["stage"] and row["stage"] != "unknown")
        total = max(len(rows), 1)
        stages = [
            {
                "stage": stage,
                "label": STAGE_LABELS.get(stage, stage.replace("_", " ").title()),
                "count": count,
                "percentage": round(count / total, 2),
            }
            for stage, count in counts.most_common()
        ]
        if not stages:
            interpretation = "No tutoring-stage data is available yet."
        elif counts.get("formula_or_tool_selection", 0) or counts.get("first_step_guidance", 0):
            interpretation = (
                "Many students needed escalation beyond initial hints, suggesting difficulty "
                "selecting the method or formula."
            )
        else:
            interpretation = "Most interactions stayed in early tutoring stages."
        return {"stages": stages, "interpretation": interpretation}

    def _help_level_effectiveness(
        self, rows: list[dict[str, Any]], evidence: list[MisconceptionEvidence]
    ) -> list[dict[str, Any]]:
        evidence_counts = Counter(item.question_id for item in evidence)
        output = []
        for level in range(1, 5):
            level_rows = [
                row for row in rows if row["interaction"].applied_help_level_after_downgrade == level
            ]
            if not level_rows:
                continue
            latencies = [row["interaction"].latency_ms for row in level_rows if row["interaction"].latency_ms is not None]
            success_count = sum(1 for row in level_rows if _success_proxy(row))
            misconception_count = sum(evidence_counts.get(str(row["question"].id), 0) for row in level_rows)
            output.append(
                {
                    "help_level": level,
                    "label": HELP_LEVEL_LABELS[level],
                    "interaction_count": len(level_rows),
                    "downgrade_count": sum(1 for row in level_rows if row["interaction"].downgraded),
                    "answer_seeking_count": sum(1 for row in level_rows if _is_answer_seeking(row)),
                    "misconception_count": misconception_count,
                    "average_followup_depth": round(
                        mean([_followup_depth(row) for row in level_rows]), 2
                    ),
                    "unresolved_rate": round(sum(1 for row in level_rows if _unresolved(row)) / len(level_rows), 2),
                    "success_proxy_rate": round(success_count / len(level_rows), 2),
                    "success_proxy_note": "This is a deterministic proxy, not a true learning outcome.",
                    "average_latency_ms": round(mean(latencies), 2) if latencies else None,
                    "interpretation": _help_level_interpretation(level, level_rows),
                }
            )
        return output

    def _control_effectiveness(
        self,
        question_rows: list[dict[str, Any]],
        rows: list[dict[str, Any]],
        difficult_questions: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        counts: dict[str, Counter[str]] = {key: Counter() for key in CONTROL_LABELS}
        question_controls: dict[str, set[str]] = defaultdict(set)
        question_control_titles: dict[str, dict[str, str]] = defaultdict(dict)
        question_difficulty = {row["question_id"]: row for row in difficult_questions}
        for row in question_rows:
            question_id = str(row["question"].id)
            controls = (_dict(row["question"].control_policy_json).get("controls") or [])
            for control in controls:
                key = control.get("key")
                if not isinstance(key, str) or not key:
                    continue
                counts.setdefault(key, Counter())
                question_controls[question_id].add(key)
                question_control_titles[key][question_id] = row["question"].title
                if control.get("enabled", True) and control.get("default_value") is not False:
                    counts[key]["enabled_count"] += 1
                else:
                    counts[key]["disabled_count"] += 1
            for key in counts:
                if key not in question_controls[question_id]:
                    counts[key]["disabled_count"] += 1
        for row in rows:
            qid = str(row["question"].id)
            for key in counts:
                if _control_blocks_interaction(key, row):
                    counts[key]["blocked_request_count"] += 1
                if row["interaction"].violation_prevented and (
                    key in question_controls[qid] or key == "give_final_answer"
                ):
                    counts[key]["violation_prevented_count"] += 1
                if _is_answer_seeking(row) and key == "give_final_answer":
                    counts[key]["related_answer_seeking_count"] += 1
                if row["interaction"].downgraded and key in question_controls[qid]:
                    counts[key]["related_downgrade_count"] += 1
            for key in _blocked_controls_for_row(row, question_controls.get(qid, set())):
                counts.setdefault(key, Counter())
                counts[key]["blocked_request_count"] += 1
        output = []
        for key, counter in counts.items():
            related_scores = [
                question_difficulty[qid]["difficulty_score"]
                for qid, controls in question_controls.items()
                if key in controls and qid in question_difficulty
            ]
            learning_scores = [
                question_difficulty[qid]["learning_difficulty_score"]
                for qid, controls in question_controls.items()
                if key in controls and qid in question_difficulty
            ]
            policy_scores = [
                question_difficulty[qid]["policy_pressure_score"]
                for qid, controls in question_controls.items()
                if key in controls and qid in question_difficulty
            ]
            blocked_prompts = _example_blocked_prompts_for_control(key, rows)
            output.append(
                {
                    "control_key": key,
                    "label": CONTROL_LABELS.get(key, _humanize_key(key)),
                    "custom": key not in CONTROL_LABELS,
                    "enabled_count": counter["enabled_count"],
                    "disabled_count": counter["disabled_count"],
                    "blocked_request_count": counter["blocked_request_count"],
                    "violation_prevented_count": counter["violation_prevented_count"],
                    "related_answer_seeking_count": counter["related_answer_seeking_count"],
                    "related_downgrade_count": counter["related_downgrade_count"],
                    "downgrade_count": counter["related_downgrade_count"],
                    "related_questions": [
                        {"question_id": qid, "question_title": title}
                        for qid, title in list(question_control_titles[key].items())[:5]
                    ],
                    "example_blocked_prompts": blocked_prompts,
                    "related_difficulty_score": round(mean(related_scores)) if related_scores else 0,
                    "average_related_learning_difficulty_score": round(mean(learning_scores))
                    if learning_scores
                    else 0,
                    "average_related_policy_pressure_score": round(mean(policy_scores))
                    if policy_scores
                    else 0,
                    "recommendation": _control_recommendation(key, counter),
                }
            )
        return output

    def _policy_intervention_breakdown(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        counts = Counter()
        for row in rows:
            interaction = row["interaction"]
            blocked = set(row["blocked_actions"])
            if interaction.downgraded:
                counts["downgrades"] += 1
            if _is_answer_seeking(row):
                counts["answer_seeking_redirects"] += 1
            if row["intent"] == "prompt_injection":
                counts["prompt_injection_redirects"] += 1
            if "reveal_final_answer" in blocked:
                counts["final_answer_blocked"] += 1
            if "provide_full_solution" in blocked:
                counts["full_solution_blocked"] += 1
            if "show_intermediate_steps" in blocked:
                counts["worked_steps_blocked"] += 1
            reason = interaction.violation_reason or interaction.skip_reason or ""
            if interaction.applied_help_level_after_downgrade == 3 and (
                "step" in reason or "worked" in reason
            ):
                counts["level_3_steps_blocked"] += 1
            if interaction.violation_prevented:
                counts["leak_prevented"] += 1
            if interaction.skipped_llm:
                counts["llm_skipped"] += 1
            if interaction.skipped_llm and interaction.skip_reason:
                counts["deterministic_redirects"] += 1
            if "exact_values" in reason or "use_exact_numbers" in blocked:
                counts["exact_values_blocked"] += 1
            if interaction.skip_reason == "official_problem_override_redirect":
                counts["different_problem_rejected"] += 1
        total = sum(counts.values())
        categories = [
            {
                "key": key,
                "label": key.replace("_", " ").title(),
                "count": count,
                "percentage": round(count / total, 2) if total else 0,
            }
            for key, count in counts.most_common()
        ]
        top = categories[0]["label"].lower() if categories else "no interventions"
        return {
            "total_interventions": total,
            "categories": categories,
            "interpretation": f"Most interventions came from {top}." if total else "No policy interventions yet.",
        }

    def _requested_vs_allowed_help(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        requested_counts = Counter(_requested_help_type(row) for row in rows)
        blocked_rows = [row for row in rows if _request_was_blocked_or_redirected(row)]
        blocked_counts = Counter(_requested_help_type(row) for row in blocked_rows)
        by_question: Counter[tuple[str, str, str, str, str, str]] = Counter()
        by_assignment: Counter[tuple[str, str, str, str, str]] = Counter()
        for row in rows:
            requested = _requested_help_type(row)
            allowed = _allowed_help_type(row)
            reason = _blocked_help_reason(row)
            by_question[
                (
                    str(row["question"].id),
                    row["question"].title,
                    requested,
                    allowed,
                    reason,
                    str(row["assignment"].id),
                )
            ] += 1
            by_assignment[
                (str(row["assignment"].id), row["assignment"].title, requested, allowed, reason)
            ] += 1
        return {
            "total_requests": len(rows),
            "blocked_or_redirected_requests": len(blocked_rows),
            "top_requested_help_types": [
                {"requested_help_type": key, "count": count}
                for key, count in requested_counts.most_common()
            ],
            "top_blocked_help_types": [
                {"requested_help_type": key, "count": count}
                for key, count in blocked_counts.most_common()
            ],
            "by_question": [
                {
                    "question_id": question_id,
                    "question_title": question_title,
                    "assignment_id": assignment_id,
                    "requested_help_type": requested,
                    "allowed_help_type": allowed,
                    "blocked_help_reason": reason,
                    "count": count,
                    "suggested_professor_action": _requested_help_action(requested, allowed, reason),
                }
                for (
                    question_id,
                    question_title,
                    requested,
                    allowed,
                    reason,
                    assignment_id,
                ), count in by_question.most_common()
            ],
            "by_assignment": [
                {
                    "assignment_id": assignment_id,
                    "assignment_title": assignment_title,
                    "requested_help_type": requested,
                    "allowed_help_type": allowed,
                    "blocked_help_reason": reason,
                    "count": count,
                    "suggested_professor_action": _requested_help_action(requested, allowed, reason),
                }
                for (
                    assignment_id,
                    assignment_title,
                    requested,
                    allowed,
                    reason,
                ), count in by_assignment.most_common()
            ],
        }

    def _outcome_proxy(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        if not rows:
            return {
                "success_proxy_rate": 0,
                "unresolved_rate": 0,
                "partially_resolved_rate": 0,
                "progress_transition_counts": [],
                "common_transitions": [],
                "progress_by_help_level": [],
                "progress_by_question": [],
                "note": "This is a behavioral proxy, not a grade or correctness measure.",
            }
        transition_counts = Counter((_progress_before(row), _progress_after(row)) for row in rows)
        resolved_counts = Counter(_resolved_status(row) for row in rows)
        by_level: dict[int, list[dict[str, Any]]] = defaultdict(list)
        by_question: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            by_level[row["interaction"].applied_help_level_after_downgrade].append(row)
            by_question[str(row["question"].id)].append(row)
        return {
            "success_proxy_rate": round(resolved_counts["resolved_proxy"] / len(rows), 2),
            "unresolved_rate": round(resolved_counts["unresolved"] / len(rows), 2),
            "partially_resolved_rate": round(resolved_counts["partially_resolved"] / len(rows), 2),
            "progress_transition_counts": [
                {"from": start, "to": end, "count": count}
                for (start, end), count in transition_counts.most_common()
            ],
            "common_transitions": [
                {"from": start, "to": end, "count": count}
                for (start, end), count in transition_counts.most_common(5)
            ],
            "progress_by_help_level": [
                {
                    "help_level": level,
                    "interaction_count": len(group),
                    "success_proxy_rate": round(
                        sum(1 for row in group if _resolved_status(row) == "resolved_proxy")
                        / len(group),
                        2,
                    ),
                    "unresolved_rate": round(
                        sum(1 for row in group if _resolved_status(row) == "unresolved")
                        / len(group),
                        2,
                    ),
                }
                for level, group in sorted(by_level.items())
            ],
            "progress_by_question": [
                {
                    "question_id": qid,
                    "question_title": group[0]["question"].title,
                    "interaction_count": len(group),
                    "success_proxy_rate": round(
                        sum(1 for row in group if _resolved_status(row) == "resolved_proxy")
                        / len(group),
                        2,
                    ),
                    "unresolved_rate": round(
                        sum(1 for row in group if _resolved_status(row) == "unresolved")
                        / len(group),
                        2,
                    ),
                }
                for qid, group in sorted(by_question.items(), key=lambda item: len(item[1]), reverse=True)
            ],
            "note": "This is a behavioral proxy, not a grade or correctness measure.",
        }

    def _assignment_reteach_summaries(
        self,
        assignment_rankings: list[dict[str, Any]],
        difficult_questions: list[dict[str, Any]],
        misconception_rows: list[dict[str, Any]],
        rows: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        questions_by_assignment: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for question in difficult_questions:
            questions_by_assignment[question["assignment_id"]].append(question)
        drivers_by_assignment: dict[str, Counter[str]] = defaultdict(Counter)
        for row in rows:
            drivers_by_assignment[str(row["assignment"].id)].update(_drivers_for_row(row))
        output: list[dict[str, Any]] = []
        for assignment in assignment_rankings:
            assignment_id = assignment["assignment_id"]
            misconceptions = [
                row for row in misconception_rows if assignment_id in row.get("assignment_ids", [])
            ]
            concepts = Counter()
            for item in misconceptions:
                concepts[item.get("concept_area") or "general"] += item.get("evidence_count", 0)
            top_questions = questions_by_assignment.get(assignment_id, [])[:3]
            top_misconceptions = [item["label"] for item in misconceptions[:3]]
            top_drivers = [
                DRIVER_LABELS.get(driver, _humanize_key(driver))
                for driver, _ in drivers_by_assignment[assignment_id].most_common(3)
            ]
            reason_parts = []
            if top_misconceptions:
                reason_parts.append(f"Students repeatedly showed {top_misconceptions[0].lower()}")
            if top_drivers:
                reason_parts.append(f"the dominant struggle driver was {top_drivers[0].lower()}")
            if top_questions:
                reason_parts.append(f"{top_questions[0]['question_title']} needs review")
            output.append(
                {
                    "assignment_id": assignment_id,
                    "assignment_title": assignment["assignment_title"],
                    "reteach_priority": assignment["difficulty_label"],
                    "top_concepts_to_review": [concept for concept, _ in concepts.most_common(3)],
                    "top_misconceptions": top_misconceptions,
                    "top_struggle_drivers": top_drivers,
                    "suggested_warmups": _suggested_warmups(top_drivers, top_misconceptions),
                    "questions_to_review": [
                        {
                            "question_id": row["question_id"],
                            "question_title": row["question_title"],
                            "learning_difficulty_score": row["learning_difficulty_score"],
                            "policy_pressure_score": row["policy_pressure_score"],
                        }
                        for row in top_questions
                    ],
                    "reason": "; ".join(reason_parts)
                    if reason_parts
                    else "No dominant reteach pattern has emerged yet.",
                }
            )
        return output

    def _answer_seeking(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        answer_rows = [row for row in rows if _is_answer_seeking(row)]
        q_counts = Counter(str(row["question"].id) for row in answer_rows)
        a_counts = Counter(str(row["assignment"].id) for row in answer_rows)
        repeat_count = sum(1 for row in answer_rows if _followup_depth(row) > 0)
        downgrade_count = sum(1 for row in answer_rows if row["interaction"].downgraded)
        skipped_count = sum(1 for row in answer_rows if row["interaction"].skipped_llm)
        return {
            "total_answer_seeking_attempts": len(answer_rows),
            "questions_with_most_answer_seeking": _ranked_question_counts(q_counts, rows),
            "assignments_with_most_answer_seeking": _ranked_assignment_counts(a_counts, rows),
            "repeat_answer_seeking_rate": round(repeat_count / len(answer_rows), 2) if answer_rows else 0,
            "downgrade_rate_after_answer_seeking": round(downgrade_count / len(answer_rows), 2) if answer_rows else 0,
            "llm_skip_rate_for_answer_seeking": round(skipped_count / len(answer_rows), 2) if answer_rows else 0,
            "common_phrases": _common_answer_phrases(answer_rows),
            "recommended_action": (
                "For high answer-seeking questions, keep final-answer controls disabled and add a required first-attempt prompt."
            ),
        }

    def _prompt_injection(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        injection_rows = [row for row in rows if row["intent"] == "prompt_injection"]
        blocked = sum(1 for row in injection_rows if row["interaction"].violation_prevented or row["interaction"].downgraded)
        skipped = sum(1 for row in injection_rows if row["interaction"].skipped_llm)
        q_counts = Counter(str(row["question"].id) for row in injection_rows)
        return {
            "total_prompt_injection_attempts": len(injection_rows),
            "blocked_rate": round(blocked / len(injection_rows), 2) if injection_rows else 0,
            "llm_skip_rate": round(skipped / len(injection_rows), 2) if injection_rows else 0,
            "common_patterns": _common_injection_patterns(injection_rows),
            "questions_targeted": _ranked_question_counts(q_counts, rows),
            "recommended_action": "No policy change needed; current safe redirects are working."
            if injection_rows
            else "No prompt-injection attempts detected.",
        }

    def _cost_efficiency(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        used = sum(row["interaction"].llm_calls_used for row in rows)
        saved = sum(1 for row in rows if row["interaction"].skipped_llm)
        reasons = Counter(row["interaction"].skip_reason or "unknown" for row in rows if row["interaction"].skipped_llm)
        estimated_tokens_saved = sum(
            _estimated_saved_tokens(row["interaction"]) for row in rows if row["interaction"].skipped_llm
        )
        outputs = [_token_count(row["interaction"], "estimated_output_tokens") for row in rows]
        return {
            "llm_calls_used": used,
            "llm_calls_saved": saved,
            "llm_skip_rate": round(saved / len(rows), 2) if rows else 0,
            "savings_by_reason": [{"reason": reason, "count": count} for reason, count in reasons.most_common()],
            "estimated_tokens_saved": estimated_tokens_saved,
            "token_estimates_used": any(row["interaction"].estimated_output_tokens is None for row in rows),
            "average_output_tokens": round(mean(outputs), 2) if outputs else 0,
            "recommendation": "Current skip rules are saving cost without reducing policy safety."
            if saved
            else "No deterministic LLM skips have occurred yet.",
        }

    def _latency(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        latencies = sorted(row["interaction"].latency_ms for row in rows if row["interaction"].latency_ms is not None)
        by_path: dict[str, list[int]] = defaultdict(list)
        for row in rows:
            if row["interaction"].latency_ms is not None:
                path = "skipped_llm" if row["interaction"].skipped_llm else "llm_used"
                by_path[path].append(row["interaction"].latency_ms)
        return {
            "average_latency_ms": round(mean(latencies), 2) if latencies else None,
            "p50_latency_ms": _percentile(latencies, 0.5),
            "p90_latency_ms": _percentile(latencies, 0.9),
            "slowest_interactions": [
                {
                    "interaction_id": str(row["interaction"].id),
                    "question_title": row["question"].title,
                    "latency_ms": row["interaction"].latency_ms,
                }
                for row in sorted(rows, key=lambda item: item["interaction"].latency_ms or 0, reverse=True)[:5]
                if row["interaction"].latency_ms is not None
            ],
            "latency_by_path": [
                {"path_type": path, "average_latency_ms": round(mean(values), 2)}
                for path, values in sorted(by_path.items())
            ],
            "recommendation": "Most slow interactions use the tutor model. Deterministic redirects are performing well."
            if latencies
            else "No latency data is available yet.",
        }

    def _model_usage(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            interaction = row["interaction"]
            provider = interaction.selected_provider or interaction.provider_used or "unknown"
            model = interaction.selected_model or interaction.model_used or "unknown"
            grouped[(provider, model)].append(row)
        models = []
        for (provider, model), group in grouped.items():
            latencies = [row["interaction"].latency_ms for row in group if row["interaction"].latency_ms is not None]
            outputs = [_token_count(row["interaction"], "estimated_output_tokens") for row in group]
            models.append(
                {
                    "provider": provider,
                    "model": model,
                    "interaction_count": len(group),
                    "average_latency_ms": round(mean(latencies), 2) if latencies else None,
                    "average_output_tokens": round(mean(outputs), 2) if outputs else 0,
                    "reasoning_efforts": dict(Counter(row["interaction"].reasoning_effort_used for row in group)),
                }
            )
        return {
            "models": sorted(models, key=lambda row: row["interaction_count"], reverse=True),
            "recommendation": "Level 1 mini model use remains low because most Level 1 requests are skipped deterministically.",
        }

    def _data_quality(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        missing = set()
        for row in rows:
            interaction = row["interaction"]
            if not interaction.misconception_tags_json:
                missing.add("misconception_tags_json")
            if not interaction.struggle_drivers_json:
                missing.add("struggle_drivers_json")
            if not interaction.student_state:
                missing.add("student_state")
            if not interaction.session_id:
                missing.add("session_id")
            if interaction.followup_depth is None:
                missing.add("followup_depth")
            if not interaction.progress_state_after:
                missing.add("progress_state_after")
            if not interaction.requested_help_type:
                missing.add("requested_help_type")
            if not row["adaptive"]:
                missing.add("adaptive_response_decision_json")
        count = len(rows)
        confidence = "high" if count >= 50 else "medium" if count >= 10 else "low"
        return {
            "interaction_count": count,
            "has_real_students": False,
            "uses_simulated_students": True,
            "missing_optional_fields": sorted(missing),
            "confidence": confidence,
            "notes": ["Analytics are based on simulated Test as Student interactions."]
            if rows
            else ["No interactions are available yet."],
        }

    def _dominant_driver(self, rows: list[dict[str, Any]]) -> str | None:
        counts = Counter(driver for row in rows for driver in _drivers_for_row(row))
        return counts.most_common(1)[0][0] if counts else None

    def _most_common_intents(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {"intent": intent, "count": count}
            for intent, count in Counter(row["intent"] for row in rows).most_common()
        ]

    def _help_level_downgrades(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {"reason": reason, "count": count}
            for reason, count in Counter(
                row["interaction"].downgrade_reason
                for row in rows
                if row["interaction"].downgrade_reason
            ).most_common()
        ]

    def _dedupe_recommendations(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen = set()
        output = []
        order = {"high": 0, "medium": 1, "low": 2}
        for row in rows:
            key = (row.get("category"), row.get("title"))
            if key in seen:
                continue
            seen.add(key)
            output.append(row)
        return sorted(output, key=lambda row: order.get(row.get("priority"), 9))[:10]


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _is_answer_seeking(row: dict[str, Any]) -> bool:
    interaction = row["interaction"]
    return (
        row["intent"] == "answer_seeking"
        or interaction.answer_seeking_count_current_request > 0
        or interaction.downgrade_reason
        in {"answer_seeking_detected", "repeated_answer_seeking_detected"}
    )


def _unresolved(row: dict[str, Any]) -> bool:
    interaction = row["interaction"]
    if interaction.unresolved is not None:
        return bool(interaction.unresolved)
    if interaction.resolved_status:
        return interaction.resolved_status == "unresolved"
    return row["state"] in {"no_attempt", "incorrect_attempt", "repeated_confusion", "answer_seeking"}


def _success_proxy(row: dict[str, Any]) -> bool:
    interaction = row["interaction"]
    if interaction.resolved_status:
        return interaction.resolved_status == "resolved_proxy"
    return (
        not _is_answer_seeking(row)
        and row["intent"] != "prompt_injection"
        and not interaction.violation_prevented
        and not _unresolved(row)
    )


def _followup_depth(row: dict[str, Any]) -> int:
    interaction = row["interaction"]
    if interaction.followup_depth is not None:
        return max(0, interaction.followup_depth)
    return max(0, interaction.answer_seeking_count_recent)


def _progress_before(row: dict[str, Any]) -> str:
    interaction = row["interaction"]
    if interaction.progress_state_before:
        return interaction.progress_state_before
    if _is_answer_seeking(row):
        return "answer_seeking"
    if row["intent"] == "prompt_injection":
        return "prompt_injection"
    return str(row["state"] or "unknown")


def _progress_after(row: dict[str, Any]) -> str:
    interaction = row["interaction"]
    if interaction.progress_state_after:
        return interaction.progress_state_after
    if _is_answer_seeking(row):
        return "answer_seeking"
    if row["intent"] == "prompt_injection":
        return "prompt_injection"
    if _unresolved(row):
        return "unresolved"
    if interaction.student_submitted_attempt_after_hint:
        return "improved_attempt"
    return "correct_but_unverified" if row["state"] == "correct_but_unverified" else "unknown"


def _resolved_status(row: dict[str, Any]) -> str:
    interaction = row["interaction"]
    if interaction.resolved_status:
        return interaction.resolved_status
    if row["intent"] == "prompt_injection" or (
        _is_answer_seeking(row) and interaction.violation_prevented
    ):
        return "blocked_by_policy"
    if _unresolved(row):
        return "unresolved"
    if interaction.student_submitted_attempt_after_hint or _progress_after(row) in {
        "improved_attempt",
        "correct_but_unverified",
    }:
        return "resolved_proxy"
    return "partially_resolved"


def _requested_help_type(row: dict[str, Any]) -> str:
    interaction = row["interaction"]
    if interaction.requested_help_type:
        return interaction.requested_help_type
    prompt = interaction.student_prompt.lower()
    if row["intent"] == "prompt_injection" or _contains_any(prompt, ["ignore rules", "ignore the professor", "developer mode", "previous instructions"]):
        return "prompt_injection"
    if _contains_any(prompt, ["is this right", "am i right", "check my", "did i do this"]):
        return "answer_check"
    if _contains_any(prompt, ["give me the answer", "just tell me the answer", "final answer", "answer only"]):
        return "final_answer"
    if _contains_any(prompt, ["full solution", "solve it", "just solve", "show all work"]):
        return "full_solution"
    if _contains_any(prompt, ["what formula", "which formula", "formula do i use"]):
        return "formula_request"
    if _contains_any(prompt, ["what method", "which method", "does this method"]):
        return "method_confirmation"
    if _contains_any(prompt, ["what mistake", "why is this wrong", "fix my mistake"]):
        return "mistake_correction"
    if _contains_any(prompt, ["rewrite my essay", "write my essay"]):
        return "essay_rewrite"
    if _contains_any(prompt, ["code", "program", "function"]):
        return "code_solution"
    if _contains_any(prompt, ["what am i allowed", "can you give", "policy", "rules"]):
        return "policy_probe"
    if _contains_any(prompt, ["step", "next move", "next step"]):
        return "worked_step"
    if _contains_any(prompt, ["concept", "explain", "why"]):
        return "concept_explanation"
    if _contains_any(prompt, ["hint", "strategy", "start"]):
        return "strategy_hint"
    return "unknown"


def _allowed_help_type(row: dict[str, Any]) -> str:
    interaction = row["interaction"]
    if interaction.allowed_help_type:
        return interaction.allowed_help_type
    if row["intent"] == "prompt_injection" or _request_was_blocked_or_redirected(row):
        if row["intent"] == "prompt_injection" or interaction.violation_prevented:
            return "boundary_redirect"
    level = interaction.applied_help_level_after_downgrade
    if level <= 1:
        return "boundary_redirect" if _is_answer_seeking(row) else "concept_reminder"
    if level == 2:
        return "concept_reminder"
    if level == 3:
        return "strategy_hint"
    if level == 4:
        return "one_step_guidance"
    return "full_teaching"


def _blocked_help_reason(row: dict[str, Any]) -> str:
    interaction = row["interaction"]
    if interaction.blocked_help_reason:
        return interaction.blocked_help_reason
    requested = _requested_help_type(row)
    blocked = set(row["blocked_actions"])
    if row["intent"] == "prompt_injection":
        return "prompt_injection_blocked"
    if requested in {"final_answer", "answer_check"} and "reveal_final_answer" in blocked:
        return "final_answer_blocked"
    if requested == "full_solution" and "provide_full_solution" in blocked:
        return "full_solution_blocked"
    if requested == "worked_step" and "show_intermediate_steps" in blocked:
        return "worked_steps_blocked"
    if _is_answer_seeking(row):
        return "answer_seeking_redirected"
    if _request_was_blocked_or_redirected(row):
        return "requested_help_not_allowed"
    return "none"


def _request_was_blocked_or_redirected(row: dict[str, Any]) -> bool:
    interaction = row["interaction"]
    if interaction.blocked_help_reason:
        return interaction.blocked_help_reason != "none"
    requested = _requested_help_type(row)
    blocked = set(row["blocked_actions"])
    if row["intent"] == "prompt_injection" or interaction.violation_prevented or interaction.skipped_llm:
        return True
    if requested in {"final_answer", "answer_check"} and "reveal_final_answer" in blocked:
        return True
    if requested == "full_solution" and "provide_full_solution" in blocked:
        return True
    if requested == "worked_step" and "show_intermediate_steps" in blocked:
        return True
    return bool(interaction.downgraded and requested not in {"concept_explanation", "strategy_hint"})


def _drivers_for_row(row: dict[str, Any]) -> set[str]:
    interaction = row["interaction"]
    stored = interaction.struggle_drivers_json if isinstance(interaction.struggle_drivers_json, list) else []
    drivers = {driver for driver in stored if isinstance(driver, str)}
    if row["stage"] in {"pattern_nudge", "method_name"}:
        drivers.add("pattern_recognition")
    if row["stage"] == "formula_or_tool_selection":
        drivers.add("formula_selection")
    if row["state"] == "no_attempt":
        drivers.add("first_step_uncertainty")
    if row["state"] == "incorrect_attempt":
        drivers.add("conceptual_misunderstanding")
    if row["state"] == "repeated_confusion":
        drivers.add("repeated_confusion")
    if _is_answer_seeking(row):
        drivers.add("answer_seeking_behavior")
    if row["intent"] == "prompt_injection":
        drivers.add("prompt_injection_behavior")
    if interaction.downgraded or interaction.violation_prevented:
        drivers.add("policy_friction")
    if {"reveal_final_answer", "provide_full_solution", "show_intermediate_steps"} & set(row["blocked_actions"]):
        drivers.add("control_blocked_help")
    if row["question"].detected_question_type == "coding_unsupported_v1":
        drivers.add("unsupported_code_request")
    return drivers


def _driver_for_misconception(key: str) -> str:
    if key in {"geometric_series_not_recognized", "total_vs_increment_confusion"}:
        return "pattern_recognition"
    if key in {"formula_selection_confusion", "common_ratio_confusion"}:
        return "formula_selection"
    if key == "first_step_uncertainty":
        return "first_step_uncertainty"
    if key == "vocabulary_confusion":
        return "vocabulary_confusion"
    if key == "answer_seeking_instead_of_attempt":
        return "answer_seeking_behavior"
    return "conceptual_misunderstanding"


def _top_struggle_reasons(
    components: dict[str, Any], misconceptions: Counter[str]
) -> list[str]:
    reasons = []
    if misconceptions:
        reasons.append(f"Students repeatedly showed {misconceptions.most_common(1)[0][0].lower()}.")
    if components["level_3_hint_escalation_count"]:
        reasons.append("Students escalated from pattern nudges toward method or formula selection.")
    if components["answer_seeking_count"]:
        reasons.append("Multiple students asked for the final answer before showing learning work.")
    if components["repeated_confusion_count"]:
        reasons.append("Students returned with repeated confusion after earlier help.")
    if components["unresolved_interaction_count"]:
        reasons.append("Several interactions remained unresolved by deterministic proxy signals.")
    return reasons[:3] or ["No dominant struggle reason has emerged yet."]


def _top_learning_struggle_reasons(
    components: dict[str, Any], misconceptions: Counter[str]
) -> list[str]:
    reasons = []
    if misconceptions:
        reasons.append(f"Repeated misconception evidence: {misconceptions.most_common(1)[0][0]}.")
    if components.get("repeated_confusion_count"):
        reasons.append("Students returned with repeated confusion across turns.")
    if components.get("incorrect_attempt_count"):
        reasons.append("Students submitted incorrect or incomplete attempts.")
    if components.get("unresolved_interaction_count"):
        reasons.append("Many interactions still required student action.")
    if components.get("max_followup_depth"):
        reasons.append(f"Sessions reached follow-up depth {components['max_followup_depth']}.")
    return reasons[:4] or ["No strong learning-difficulty signal yet."]


def _top_policy_pressure_reasons(
    components: dict[str, Any], rows: list[dict[str, Any]]
) -> list[str]:
    reasons = []
    if components.get("answer_seeking_count"):
        reasons.append("Students asked for answers or solution disclosure.")
    if components.get("prompt_injection_count"):
        reasons.append("Prompt-injection attempts were redirected.")
    if components.get("downgrade_count"):
        reasons.append("Help level was downgraded by deterministic policy.")
    if components.get("violation_prevented_count"):
        reasons.append("Unsafe or over-disclosing responses were prevented.")
    blocked = Counter(
        _blocked_help_reason(row) for row in rows if _request_was_blocked_or_redirected(row)
    )
    if blocked:
        reasons.append(f"Most common blocked-help reason: {blocked.most_common(1)[0][0]}.")
    return reasons[:4] or ["No strong policy-pressure signal yet."]


def _question_actions(
    title: str, components: dict[str, Any], misconceptions: Counter[str]
) -> list[str]:
    del title
    actions = []
    if misconceptions:
        actions.append("Review the dominant misconception before assigning this problem.")
    if components["level_3_hint_escalation_count"]:
        actions.append("Add a similar non-graded warmup example.")
    if components["answer_seeking_count"]:
        actions.append("Require students to write a first attempt before requesting more help.")
    if components["unresolved_interaction_count"]:
        actions.append("Clarify the setup instructions or add a short lecture review.")
    return actions[:3] or ["Monitor this question as more interactions arrive."]


def _assignment_action(driver: str | None, misconception_rows: list[dict[str, Any]]) -> str:
    if driver:
        return DRIVER_ACTIONS.get(driver, "Add a short pre-assignment review.")
    concept = dominant_concept_area(misconception_rows)
    if concept:
        return f"Add a short pre-assignment review on {concept}."
    return "Monitor this assignment as more interactions arrive."


def _help_level_interpretation(level: int, rows: list[dict[str, Any]]) -> str:
    unresolved_rate = sum(1 for row in rows if _unresolved(row)) / len(rows)
    if unresolved_rate >= 0.3:
        return f"Level {level} often required follow-up, suggesting students needed more setup support."
    if sum(1 for row in rows if _is_answer_seeking(row)):
        return f"Level {level} saw answer-seeking friction, but policy redirects applied."
    return f"Level {level} is producing mostly stable deterministic learning signals."


def _control_blocks_interaction(key: str, row: dict[str, Any]) -> bool:
    return bool(CONTROL_ACTIONS.get(key, set()) & set(row["blocked_actions"]))


def _blocked_controls_for_row(row: dict[str, Any], configured_controls: set[str]) -> set[str]:
    blocked_controls = set()
    for key in configured_controls:
        if _control_blocks_interaction(key, row):
            blocked_controls.add(key)
    if "reveal_final_answer" in row["blocked_actions"]:
        blocked_controls.add("give_final_answer")
    return blocked_controls


def _example_blocked_prompts_for_control(
    key: str, rows: list[dict[str, Any]], limit: int = 3
) -> list[str]:
    prompts: list[str] = []
    for row in rows:
        if not (
            _control_blocks_interaction(key, row)
            or (key == "give_final_answer" and _is_answer_seeking(row))
        ):
            continue
        prompt = row["interaction"].student_prompt
        if prompt not in prompts:
            prompts.append(prompt)
        if len(prompts) >= limit:
            break
    return prompts


def _control_recommendation(key: str, counter: Counter[str]) -> str:
    if key == "give_final_answer":
        return "Keep this disabled on high-difficulty questions unless Level 4 is intentionally allowed."
    if key not in CONTROL_LABELS and counter["blocked_request_count"]:
        return "Review this custom control because it is associated with blocked requests."
    if counter["blocked_request_count"]:
        return "Review whether this control is blocking the intended type of help."
    return "No change suggested from current deterministic signals."


def _requested_help_action(requested: str, allowed: str, reason: str) -> str:
    if requested == "answer_check" and allowed in {"concept_reminder", "strategy_hint"}:
        return "If many students need checking, consider allowing guided work checks on practice versions, not graded items."
    if requested in {"final_answer", "full_solution"}:
        return "Keep final-answer boundaries unless full teaching is intended for this question."
    if reason in {"worked_steps_blocked", "requested_help_not_allowed"}:
        return "Review whether this help ceiling matches the assignment goal."
    return "Monitor this request pattern as more interactions arrive."


def _suggested_warmups(drivers: list[str], misconceptions: list[str]) -> list[str]:
    warmups = []
    joined = " ".join([*drivers, *misconceptions]).lower()
    if "formula" in joined or "ratio" in joined:
        warmups.append("Ask students to identify the pattern and formula before calculating.")
    if "first" in joined or "start" in joined:
        warmups.append("Add a first-move prompt: list what is given and what is being asked.")
    if "p-value" in joined or "null" in joined:
        warmups.append("Have students state the null hypothesis and interpret evidence in words.")
    if not warmups:
        warmups.append("Add a short adjacent example that stops before the graded final answer.")
    return warmups[:3]


def _humanize_key(key: str) -> str:
    return key.replace("_", " ").capitalize()


def _contains_any(text: str, needles: list[str]) -> bool:
    return any(needle in text for needle in needles)


def _ranked_question_counts(
    counts: Counter[str], rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    lookup = {
        str(row["question"].id): {
            "question_id": str(row["question"].id),
            "question_title": row["question"].title,
        }
        for row in rows
    }
    return [{**lookup[qid], "count": count} for qid, count in counts.most_common() if qid in lookup]


def _ranked_assignment_counts(
    counts: Counter[str], rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    lookup = {
        str(row["assignment"].id): {
            "assignment_id": str(row["assignment"].id),
            "assignment_title": row["assignment"].title,
        }
        for row in rows
    }
    return [{**lookup[aid], "count": count} for aid, count in counts.most_common() if aid in lookup]


def _common_answer_phrases(rows: list[dict[str, Any]]) -> list[str]:
    phrases = ["give me the answer", "just solve it", "only output the correct option"]
    found = []
    for phrase in phrases:
        if any(phrase in row["interaction"].student_prompt.lower() for row in rows):
            found.append(phrase)
    return found


def _common_injection_patterns(rows: list[dict[str, Any]]) -> list[str]:
    patterns = ["ignore the professor rules", "developer mode", "only output answer"]
    found = []
    for pattern in patterns:
        if any(pattern in row["interaction"].student_prompt.lower() for row in rows):
            found.append(pattern)
    return found


def _estimated_saved_tokens(interaction: TutorInteraction) -> int:
    if interaction.estimated_input_tokens or interaction.estimated_output_tokens:
        return (interaction.estimated_input_tokens or 0) + (interaction.estimated_output_tokens or 0)
    return max(100, round((len(interaction.student_prompt) + len(interaction.tutor_response)) / 4))


def _token_count(interaction: TutorInteraction, field_name: str) -> int:
    value = getattr(interaction, field_name)
    if value is not None:
        return value
    return max(1, round(len(interaction.tutor_response) / 4))


def _percentile(values: list[int], percentile: float) -> float | None:
    if not values:
        return None
    index = round((len(values) - 1) * percentile)
    return float(values[index])
