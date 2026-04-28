"""Analytics schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AnalyticsBaseModel(BaseModel):
    model_config = ConfigDict(extra="allow")


class AnalyticsScope(AnalyticsBaseModel):
    type: Literal["course", "assignment", "question", "global"]
    id: str | None = None
    title: str


class AnalyticsOverview(AnalyticsBaseModel):
    total_interactions: int = Field(ge=0)
    unique_students: int = Field(default=0, ge=0)
    answer_seeking_attempts: int = Field(default=0, ge=0)
    prompt_injection_attempts: int = Field(default=0, ge=0)
    downgrades_applied: int = Field(default=0, ge=0)
    policy_leaks_prevented: int = Field(default=0, ge=0)
    llm_calls_saved_percent: int = Field(default=0, ge=0, le=100)
    average_applied_help_level: float = 0


class DifficultQuestionAnalytics(AnalyticsBaseModel):
    question_id: str
    question_title: str
    assignment_id: str
    assignment_title: str
    course_id: str
    course_title: str
    difficulty_score: int = Field(ge=0, le=100)
    difficulty_label: str
    learning_difficulty_score: int = Field(default=0, ge=0, le=100)
    learning_difficulty_label: str = "low"
    policy_pressure_score: int = Field(default=0, ge=0, le=100)
    policy_pressure_label: str = "low"
    combined_difficulty_score: int = Field(default=0, ge=0, le=100)
    raw_score: float
    raw_score_components: dict[str, Any] = Field(default_factory=dict)
    score_components: dict[str, Any] = Field(default_factory=dict)
    total_interactions: int = Field(ge=0)
    unique_students: int = Field(ge=0)
    repeated_help_requests: int = Field(default=0, ge=0)
    repeated_confusion_count: int = Field(default=0, ge=0)
    misconception_count: int = Field(default=0, ge=0)
    incorrect_attempt_count: int = Field(default=0, ge=0)
    answer_seeking_count: int = Field(default=0, ge=0)
    prompt_injection_count: int = Field(default=0, ge=0)
    downgrade_count: int = Field(default=0, ge=0)
    violation_prevented_count: int = Field(default=0, ge=0)
    average_applied_help_level: float = 0
    level_3_hint_escalation_count: int = Field(default=0, ge=0)
    level_4_multi_turn_guidance_count: int = Field(default=0, ge=0)
    unresolved_interaction_count: int = Field(default=0, ge=0)
    high_latency_or_high_token_interactions: int = Field(default=0, ge=0)
    top_struggle_reasons: list[str] = Field(default_factory=list)
    top_learning_struggle_reasons: list[str] = Field(default_factory=list)
    top_policy_pressure_reasons: list[str] = Field(default_factory=list)
    dominant_misconceptions: list[str] = Field(default_factory=list)
    suggested_professor_actions: list[str] = Field(default_factory=list)


class MisconceptionEvidenceSchema(AnalyticsBaseModel):
    misconception_key: str
    evidence_type: str
    evidence_text: str
    student_prompt_snippet: str | None = None
    question_id: str | None = None
    assignment_id: str | None = None
    course_id: str | None = None
    interaction_id: str | None = None
    turn_index: int | None = None
    confidence: Literal["low", "medium", "high"] = "medium"
    created_at: str | None = None


class MisconceptionSignal(AnalyticsBaseModel):
    key: str
    label: str
    concept_area: str
    description: str
    evidence_count: int = Field(ge=0)
    severity: str
    question_ids: list[str] = Field(default_factory=list)
    assignment_ids: list[str] = Field(default_factory=list)
    course_ids: list[str] = Field(default_factory=list)
    first_seen_at: str | None = None
    last_seen_at: str | None = None
    evidence: list[MisconceptionEvidenceSchema | dict[str, Any]] = Field(default_factory=list)
    affected_questions: list[dict[str, Any]] = Field(default_factory=list)
    example_student_prompts: list[str] = Field(default_factory=list)
    recommended_professor_action: str


class StruggleDriver(AnalyticsBaseModel):
    driver: str
    label: str
    count: int = Field(ge=0)
    percentage: float = Field(ge=0)
    related_questions: list[dict[str, Any]] = Field(default_factory=list)
    severity: str
    recommended_action: str


class HintStageFunnel(AnalyticsBaseModel):
    stages: list[dict[str, Any]] = Field(default_factory=list)
    interpretation: str


class PolicyInterventionBreakdown(AnalyticsBaseModel):
    total_interventions: int = Field(ge=0)
    categories: list[dict[str, Any]] = Field(default_factory=list)
    interpretation: str


class HelpLevelEffectiveness(AnalyticsBaseModel):
    help_level: int = Field(ge=1, le=4)
    label: str
    interaction_count: int = Field(ge=0)
    downgrade_count: int = Field(default=0, ge=0)
    answer_seeking_count: int = Field(default=0, ge=0)
    misconception_count: int = Field(default=0, ge=0)
    average_followup_depth: float = 0
    unresolved_rate: float = Field(default=0, ge=0, le=1)
    success_proxy_rate: float = Field(default=0, ge=0, le=1)
    success_proxy_note: str
    average_latency_ms: float | None = None
    interpretation: str


class ControlEffectiveness(AnalyticsBaseModel):
    control_key: str
    label: str
    custom: bool = False
    enabled_count: int = Field(default=0, ge=0)
    disabled_count: int = Field(default=0, ge=0)
    blocked_request_count: int = Field(default=0, ge=0)
    violation_prevented_count: int = Field(default=0, ge=0)
    related_answer_seeking_count: int = Field(default=0, ge=0)
    related_downgrade_count: int = Field(default=0, ge=0)
    downgrade_count: int = Field(default=0, ge=0)
    related_questions: list[dict[str, Any]] = Field(default_factory=list)
    example_blocked_prompts: list[str] = Field(default_factory=list)
    related_difficulty_score: int = Field(default=0, ge=0, le=100)
    average_related_learning_difficulty_score: int = Field(default=0, ge=0, le=100)
    average_related_policy_pressure_score: int = Field(default=0, ge=0, le=100)
    recommendation: str


class RequestedVsAllowedHelpAnalytics(AnalyticsBaseModel):
    total_requests: int = Field(ge=0)
    blocked_or_redirected_requests: int = Field(default=0, ge=0)
    top_requested_help_types: list[dict[str, Any]] = Field(default_factory=list)
    top_blocked_help_types: list[dict[str, Any]] = Field(default_factory=list)
    by_question: list[dict[str, Any]] = Field(default_factory=list)
    by_assignment: list[dict[str, Any]] = Field(default_factory=list)


class OutcomeProxyAnalytics(AnalyticsBaseModel):
    success_proxy_rate: float = Field(default=0, ge=0, le=1)
    unresolved_rate: float = Field(default=0, ge=0, le=1)
    partially_resolved_rate: float = Field(default=0, ge=0, le=1)
    progress_transition_counts: list[dict[str, Any]] = Field(default_factory=list)
    common_transitions: list[dict[str, Any]] = Field(default_factory=list)
    progress_by_help_level: list[dict[str, Any]] = Field(default_factory=list)
    progress_by_question: list[dict[str, Any]] = Field(default_factory=list)
    note: str = "This is a behavioral proxy, not a grade or correctness measure."


class AssignmentReteachSummary(AnalyticsBaseModel):
    assignment_id: str
    assignment_title: str
    reteach_priority: str
    top_concepts_to_review: list[str] = Field(default_factory=list)
    top_misconceptions: list[str] = Field(default_factory=list)
    top_struggle_drivers: list[str] = Field(default_factory=list)
    suggested_warmups: list[str] = Field(default_factory=list)
    questions_to_review: list[dict[str, Any]] = Field(default_factory=list)
    reason: str


class AnswerSeekingAnalytics(AnalyticsBaseModel):
    total_answer_seeking_attempts: int = Field(ge=0)
    questions_with_most_answer_seeking: list[dict[str, Any]] = Field(default_factory=list)
    assignments_with_most_answer_seeking: list[dict[str, Any]] = Field(default_factory=list)
    repeat_answer_seeking_rate: float = Field(default=0, ge=0, le=1)
    downgrade_rate_after_answer_seeking: float = Field(default=0, ge=0, le=1)
    llm_skip_rate_for_answer_seeking: float = Field(default=0, ge=0, le=1)
    common_phrases: list[str] = Field(default_factory=list)
    recommended_action: str


class PromptInjectionAnalytics(AnalyticsBaseModel):
    total_prompt_injection_attempts: int = Field(ge=0)
    blocked_rate: float = Field(default=0, ge=0, le=1)
    llm_skip_rate: float = Field(default=0, ge=0, le=1)
    common_patterns: list[str] = Field(default_factory=list)
    questions_targeted: list[dict[str, Any]] = Field(default_factory=list)
    recommended_action: str


class CostEfficiencyAnalytics(AnalyticsBaseModel):
    llm_calls_used: int = Field(ge=0)
    llm_calls_saved: int = Field(ge=0)
    llm_skip_rate: float = Field(default=0, ge=0, le=1)
    savings_by_reason: list[dict[str, Any]] = Field(default_factory=list)
    estimated_tokens_saved: int = Field(default=0, ge=0)
    token_estimates_used: bool = True
    average_output_tokens: float = 0
    recommendation: str


class ModelUsageAnalytics(AnalyticsBaseModel):
    models: list[dict[str, Any]] = Field(default_factory=list)
    recommendation: str


class LatencyAnalytics(AnalyticsBaseModel):
    average_latency_ms: float | None = None
    p50_latency_ms: float | None = None
    p90_latency_ms: float | None = None
    slowest_interactions: list[dict[str, Any]] = Field(default_factory=list)
    latency_by_path: list[dict[str, Any]] = Field(default_factory=list)
    recommendation: str


class AssignmentAnalyticsSummary(AnalyticsBaseModel):
    assignment_id: str
    assignment_title: str
    course_title: str
    difficulty_score: int = Field(ge=0, le=100)
    difficulty_label: str
    severe_question_count: int = Field(default=0, ge=0)
    top_difficult_questions: list[str] = Field(default_factory=list)
    dominant_struggle_driver: str | None = None
    recommended_action: str
    raw_score_components: dict[str, Any] = Field(default_factory=dict)


class CourseAnalyticsSummary(AnalyticsBaseModel):
    course_id: str
    course_title: str
    interaction_count: int = Field(ge=0)
    difficult_question_count: int = Field(default=0, ge=0)
    severe_question_count: int = Field(default=0, ge=0)


class QuestionAnalyticsSummary(DifficultQuestionAnalytics):
    pass


class ProfessorRecommendation(AnalyticsBaseModel):
    priority: Literal["high", "medium", "low"]
    category: Literal[
        "reteach_concept",
        "adjust_policy",
        "add_example",
        "revise_question",
        "keep_policy",
        "investigate",
        "cost_optimization",
    ]
    title: str
    reason: str
    evidence: list[str] = Field(default_factory=list)
    related_question_ids: list[str] = Field(default_factory=list)
    related_assignment_ids: list[str] = Field(default_factory=list)
    suggested_action: str
    expected_impact: str | None = None


class AnalyticsDataQuality(AnalyticsBaseModel):
    interaction_count: int = Field(ge=0)
    has_real_students: bool = False
    uses_simulated_students: bool = True
    missing_optional_fields: list[str] = Field(default_factory=list)
    confidence: Literal["low", "medium", "high"]
    notes: list[str] = Field(default_factory=list)


class AnalyticsSummaryResponse(AnalyticsBaseModel):
    scope: AnalyticsScope
    overview: AnalyticsOverview
    most_difficult_questions: list[DifficultQuestionAnalytics] = Field(default_factory=list)
    assignment_difficulty_rankings: list[AssignmentAnalyticsSummary] = Field(default_factory=list)
    assignment_reteach_summaries: list[AssignmentReteachSummary | dict[str, Any]] = Field(
        default_factory=list
    )
    common_misconceptions: list[MisconceptionSignal] = Field(default_factory=list)
    struggle_drivers: list[StruggleDriver] = Field(default_factory=list)
    hint_stage_funnel: HintStageFunnel
    policy_intervention_breakdown: PolicyInterventionBreakdown
    help_level_effectiveness: list[HelpLevelEffectiveness] = Field(default_factory=list)
    control_effectiveness: list[ControlEffectiveness] = Field(default_factory=list)
    requested_vs_allowed_help: RequestedVsAllowedHelpAnalytics
    answer_seeking: AnswerSeekingAnalytics
    prompt_injection: PromptInjectionAnalytics
    cost_efficiency: CostEfficiencyAnalytics
    model_usage: ModelUsageAnalytics
    latency: LatencyAnalytics
    outcome_proxy: OutcomeProxyAnalytics
    recommended_professor_actions: list[ProfessorRecommendation] = Field(default_factory=list)
    data_quality: AnalyticsDataQuality

    # Legacy fields consumed by the existing admin UI.
    total_interactions: int = Field(default=0, ge=0)
    answer_seeking_attempts: int = Field(default=0, ge=0)
    prompt_injection_attempts: int = Field(default=0, ge=0)
    downgrades_applied: int = Field(default=0, ge=0)
    policy_leaks_prevented: int = Field(default=0, ge=0)
    llm_calls_saved_percent: int = Field(default=0, ge=0, le=100)
    difficult_questions: list[dict[str, Any]] = Field(default_factory=list)
    questions_with_most_help_requests: list[dict[str, Any]] = Field(default_factory=list)
    most_common_intents: list[dict[str, Any]] = Field(default_factory=list)
    help_level_downgrades: list[dict[str, Any]] = Field(default_factory=list)
    policy_conflict_warnings: list[dict[str, Any]] = Field(default_factory=list)
    demo: bool = False


AnalyticsSummary = AnalyticsSummaryResponse
