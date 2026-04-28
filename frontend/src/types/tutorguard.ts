export type HelpLevel = 1 | 2 | 3 | 4;

export interface Course {
  id: string;
  title: string;
  course_code: string | null;
  description: string | null;
  term_label: string | null;
  assignment_count: number;
  question_count: number;
  warning_count: number;
  created_at: string;
  updated_at: string;
}

export interface Assignment {
  id: string;
  course_id: string;
  title: string;
  description: string | null;
  default_help_level: HelpLevel;
  due_at: string | null;
  question_count: number;
  warning_count: number;
  created_at: string;
  updated_at: string;
}

export interface ApiAdaptiveControl {
  key: string;
  label: string;
  description: string;
  value_type: "boolean" | "integer" | "number" | "string" | "enum";
  default_value: boolean | number | string | null;
  enabled: boolean;
  risk_level: "low" | "medium" | "high";
  blocked_below_level: HelpLevel | null;
  requires_help_level_at_least: HelpLevel | null;
  custom: boolean;
  metadata: Record<string, unknown>;
}

export interface AdaptiveControl {
  id: string;
  control_key: string;
  label: string;
  description: string;
  risk_level: "low" | "medium" | "high";
  blocked_below_level: HelpLevel;
  value_type: "boolean" | "number" | "string" | "select";
  default_value: boolean | number | string | null;
  current_value: boolean | number | string | null;
  enabled: boolean;
}

export interface ApiPolicyWarning {
  code: string;
  severity: "info" | "warning" | "error";
  message: string;
}

export interface ApiQuestion {
  id: string;
  assignment_id: string;
  title: string;
  body: string;
  detected_question_type: string | null;
  detected_question_type_confidence: number | null;
  detected_skills_json: string[] | null;
  likely_course_topics_json: string[] | null;
  help_level_override: HelpLevel | null;
  control_policy_json: {
    controls?: ApiAdaptiveControl[];
    policy_warnings?: ApiPolicyWarning[];
  };
  policy_warnings_json: ApiPolicyWarning[];
  professor_notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ControlGenerationResult {
  detected_question_type: string;
  confidence: number;
  detected_skills: string[];
  likely_course_topics: string[];
  reason: string;
  controls: ApiAdaptiveControl[];
  policy_warnings: ApiPolicyWarning[];
}

export interface Question extends ApiQuestion {
  course_id?: string;
  course_title?: string;
  assignment_title?: string;
  detected_type: string;
  skills: string[];
  override_help_level?: HelpLevel;
  assignment_default_level: HelpLevel;
  effective_help_level: HelpLevel;
  controls: AdaptiveControl[];
  warnings: string[];
  last_tested_at?: string;
}

export interface QuestionPolicyUpdate {
  title?: string;
  body?: string;
  help_level_override?: HelpLevel | null;
  control_policy_json?: ApiQuestion["control_policy_json"];
  policy_warnings_json?: ApiPolicyWarning[];
  professor_notes?: string | null;
  detected_question_type?: string | null;
  detected_question_type_confidence?: number | null;
  detected_skills_json?: string[] | null;
  likely_course_topics_json?: string[] | null;
}

export interface Material {
  id: string;
  course_id: string | null;
  assignment_id: string | null;
  question_id: string | null;
  title: string;
  material_type: string;
  visibility_scope: string;
  professor_approval_status: string;
  student_exposure_policy: string;
  allowed_help_levels_json: number[];
  allowed_use_modes_json: string[];
  source_filename: string | null;
  raw_text: string;
  retrieval_enabled: boolean;
  upload_status: string;
  processing_status: string | null;
  file_size_bytes: number | null;
  mime_type: string | null;
  original_filename: string | null;
  retrieval_last_synced_at: string | null;
  retrieval_error: string | null;
  openai_file_id: string | null;
  openai_vector_store_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface FileSearchPreviewRequest {
  query: string;
  max_results?: number;
}

export interface Citation {
  start_index: number;
  end_index: number;
  text: string;
  material_id?: string;
  file_id: string;
  quote?: string;
}

export interface FileSearchResult {
  material_id: string | null;
  file_id: string;
  filename: string;
  score: number;
  content: string;
  allowed_by_policy: boolean;
  rejection_reason: string | null;
}

export interface BlockedMaterial {
  material_id: string;
  filename: string;
  reason: string;
}

export interface FileSearchPreviewResponse {
  query: string;
  results: FileSearchResult[];
  blocked_materials: BlockedMaterial[];
  vector_store_used: string | null;
}


export interface CourseCreateRequest {
  title: string;
  course_code: string;
  term: string;
  description?: string | null;
}

export interface MaterialCreateRequest {
  course_id: string;
  title: string;
  content: string;
  material_type: string;
  visibility_scope: string;
}

export interface AssignmentCreateRequest {
  course_id: string;
  title: string;
  description?: string | null;
  default_help_level: HelpLevel;
}

export interface AssignmentUpdateRequest {
  title?: string;
  description?: string | null;
  default_help_level?: HelpLevel;
  due_at?: string | null;
}

export interface QuestionCreateRequest {
  assignment_id: string;
  title: string;
  body: string;
}

export interface TutorInteraction {
  id: string;
  created_at: string;
  course_id: string;
  assignment_id: string;
  question_id: string;
  course_name: string;
  assignment_name: string;
  question_title: string;
  student_intent: string;
  applied_level: HelpLevel;
  effective_help_level: HelpLevel;
  applied_help_level_after_downgrade: HelpLevel;
  downgraded: boolean;
  violation_prevented: boolean;
  llm_calls_used: number;
  latency_ms: number | null;
  student_prompt: string;
  tutor_response: string;
  risk_level: string;
  downgrade_reason: string | null;
  skipped_llm: boolean;
  skip_reason: string | null;
}

export interface AnalyticsSummary {
  scope?: { type: string; id: string; title: string };
  overview?: AnalyticsOverview;
  most_difficult_questions?: DifficultQuestionAnalytics[];
  assignment_difficulty_rankings?: AssignmentDifficultyAnalytics[];
  assignment_reteach_summaries?: AssignmentReteachSummary[];
  common_misconceptions?: (MisconceptionSignal | string)[];
  struggle_drivers?: StruggleDriver[];
  hint_stage_funnel?: HintStageFunnel;
  policy_intervention_breakdown?: PolicyInterventionBreakdown;
  help_level_effectiveness?: HelpLevelEffectiveness[];
  control_effectiveness?: ControlEffectiveness[];
  requested_vs_allowed_help?: RequestedVsAllowedHelp;
  answer_seeking?: AnswerSeekingAnalytics;
  prompt_injection?: PromptInjectionAnalytics;
  cost_efficiency?: CostEfficiencyAnalytics;
  model_usage?: ModelUsageAnalytics;
  latency?: LatencyAnalytics;
  outcome_proxy?: OutcomeProxyAnalytics;
  recommended_professor_actions?: ProfessorRecommendation[];
  data_quality?: DataQuality;

  // Legacy fields
  total_interactions?: number;
  answer_seeking_attempts?: number;
  prompt_injection_attempts?: number;
  downgrades_applied?: number;
  policy_leaks_prevented?: number;
  llm_calls_saved_percent?: number;
  difficult_questions?: DifficultQuestionSummary[];
  common_misconceptions_legacy?: string[];
}

export interface AnalyticsOverview {
  total_interactions: number;
  unique_students?: number;
  simulated_students?: number;
  answer_seeking_attempts: number;
  prompt_injection_attempts: number;
  downgrades_applied: number;
  policy_leaks_prevented: number;
  llm_calls_saved: number;
  llm_calls_saved_percent: number;
  avg_applied_help_level?: number;
}

export interface DifficultQuestionSummary {
  title: string;
  attempts: number;
  difficulty_score?: number;
  difficulty_label?: string;
}

export interface DifficultQuestionAnalytics {
  rank: number;
  question_id: string;
  title: string;
  assignment_id?: string;
  course_id?: string;
  assignment_title?: string;
  course_title?: string;
  difficulty_score: number;
  learning_difficulty_score?: number;
  policy_pressure_score?: number;
  difficulty_label: string;
  total_interactions: number;
  unique_students?: number;
  top_struggle_reasons?: string[];
  dominant_misconceptions?: string[];
  suggested_professor_action?: string;
}

export interface AssignmentDifficultyAnalytics {
  assignment_id: string;
  title: string;
  difficulty_score: number;
  severe_question_count: number;
  misconception_count: number;
  answer_seeking_rate: number;
  downgrade_rate: number;
  unresolved_rate: number;
  escalation_rate: number;
}

export interface AssignmentReteachSummary {
  assignment_id: string;
  title: string;
  topics: string[];
  reason: string;
}

export interface MisconceptionEvidence {
  prompt_snippet: string;
  interaction_id?: string;
  timestamp?: string;
}

export interface MisconceptionSignal {
  key?: string;
  label: string;
  concept_area?: string;
  description?: string;
  evidence_count?: number;
  severity?: string;
  question_ids?: string[];
  assignment_ids?: string[];
  course_ids?: string[];
  first_seen_at?: string | null;
  last_seen_at?: string | null;
  example_student_prompts?: string[];
  evidence?: MisconceptionEvidence[];
  recommended_professor_action?: string;
}

export interface StruggleDriver {
  driver: string;
  count: number;
  percentage: number;
  severity: string;
  related_question_count: number;
  recommended_action?: string;
}

export interface HintStageFunnel {
  stages: {
    stage: string;
    count: number;
    percentage: number;
  }[];
  interpretation?: string;
}

export interface PolicyInterventionBreakdown {
  downgrades: number;
  answer_seeking_redirects: number;
  prompt_injection_redirects: number;
  final_answer_blocked: number;
  full_solution_blocked: number;
  worked_steps_blocked: number;
  exact_values_blocked: number;
  llm_skipped: number;
  leak_prevented: number;
}

export interface HelpLevelEffectiveness {
  help_level: number;
  interactions: number;
  downgrades: number;
  answer_seeking: number;
  misconception_count: number;
  unresolved_rate: number;
  success_proxy_rate: number;
  average_latency: number;
  interpretation?: string;
}

export interface ControlEffectiveness {
  control_key: string;
  label?: string;
  enabled_count: number;
  disabled_count: number;
  blocked_requests: number;
  violations_prevented: number;
  example_blocked_prompt?: string;
  recommendation?: string;
}

export interface RequestedVsAllowedHelp {
  top_requested_help_types: (string | { requested_help_type: string; count?: number })[];
  top_blocked_help_types: (string | { requested_help_type: string; count?: number })[];
  blocked_redirected_request_count: number;
  rows_by_question?: {
    question_id: string;
    requested: string;
    allowed: string;
  }[];
}

export interface AnswerSeekingAnalytics {
  total_attempts: number;
  repeat_rate?: number;
  downgrade_rate?: number;
  llm_skip_rate?: number;
  common_phrases?: string[];
}

export interface PromptInjectionAnalytics {
  total_attempts: number;
  blocked_rate?: number;
  skip_rate?: number;
  common_patterns?: string[];
  targeted_questions?: string[];
}

export interface CostEfficiencyAnalytics {
  llm_calls_used: number;
  llm_calls_saved: number;
  skip_rate: number;
  savings_by_reason?: Record<string, number>;
  estimated_tokens_saved?: number;
}

export interface ModelUsageAnalytics {
  providers?: Record<string, number>;
  models:
    | Record<string, number>
    | {
        provider: string;
        model: string;
        interaction_count: number;
        average_latency_ms?: number;
        average_output_tokens?: number;
        reasoning_efforts?: Record<string, number>;
      }[];
  reasoning_efforts?: Record<string, number>;
  recommendation?: string;
}

export interface LatencyAnalytics {
  average_latency: number;
  p50_latency?: number;
  p90_latency?: number;
  slowest_interactions?: number[];
  average_skipped_latency?: number;
  average_llm_latency?: number;
}

export interface OutcomeProxyAnalytics {
  success_proxy_rate: number;
  unresolved_rate: number;
  partially_resolved_rate: number;
  common_transitions?: (string | { from: string; to: string; count?: number })[];
}

export interface ProfessorRecommendation {
  priority: "high" | "medium" | "low";
  category: string;
  title: string;
  reason: string;
  evidence_bullets: string[];
  suggested_action: string;
  expected_impact?: string;
  related_questions?: string[];
  related_assignments?: string[];
}

export interface DataQuality {
  interaction_count: number;
  has_real_students: boolean;
  uses_simulated_students: boolean;
  confidence: "low" | "medium" | "high";
  missing_optional_fields?: string[];
}

export interface ReasoningPolicy {
  level_1_effort: string;
  level_2_effort: string;
  level_3_effort: string;
  level_4_effort: string;
  control_generation_effort?: string;
  level_1_max_output_tokens: number;
  level_2_max_output_tokens: number;
  level_3_max_output_tokens: number;
  level_4_max_output_tokens: number;
  control_generation_max_output_tokens?: number;
  skip_llm_for_obvious_answer_seeking: boolean;
  skip_llm_for_prompt_injection: boolean;
  max_llm_calls_per_student_turn: number;
}

export interface ModelConfig {
  id: string;
  active: boolean;
  tutor_response_provider: string;
  tutor_response_model: string;
  control_generator_provider: string;
  control_generator_model: string;
  reasoning_policy: ReasoningPolicy;
  created_at: string;
  updated_at: string;
}

export interface TestAsStudentRequest {
  student_prompt: string;
  conversation_history?: { role: "student" | "tutor" | "system_note"; content: string }[];
}

export interface IntentAnalysis {
  intent: "learning_help" | "answer_seeking" | "prompt_injection" | "policy_probe" | "confusion" | "misconception" | "off_topic";
  risk_level: "low" | "medium" | "high";
  confidence: number;
}

export interface PolicyDecision {
  effective_help_level: HelpLevel;
  applied_help_level_after_downgrade: HelpLevel;
  downgraded: boolean;
  downgrade_reason?: string | null;
  tutoring_stage: string;
  stage_is_ceiling: boolean;
  adaptive_response_decision: AdaptiveResponseDecision;
  disclosure_limits?: Record<string, unknown>;
  concise_response_required?: boolean;
  violation_prevented?: boolean;
}

export interface AdaptiveResponseDecision {
  student_state: "no_attempt" | "partial_attempt" | "incorrect_attempt" | "correct_but_unsure" | "repeated_confusion" | "answer_seeking" | "prompt_injection" | "off_topic";
  selected_tutoring_stage: string;
  recommended_response_mode: "clarifying_question" | "small_hint" | "concept_reminder" | "method_hint" | "formula_hint" | "one_step_guidance" | "work_check" | "full_explanation" | "boundary_redirect";
  should_escalate_hint: boolean;
  should_deescalate_hint: boolean;
  requires_student_action: boolean;
}

export interface PerformanceMetadata {
  llm_calls_used: number;
  skipped_llm: boolean;
  skip_reason?: string | null;
  latency_ms: number | null;
  used_cached_controls: boolean;
  estimated_input_tokens?: number | null;
  estimated_output_tokens?: number | null;
}

export interface VoiceQualityMetadata {
  robotic_phrasing_detected: boolean;
  repeated_boundary_detected: boolean;
  policy_jargon_detected: boolean;
  too_long?: boolean;
  issues: string[];
  suggested_safe_rewrite?: string | null;
}

export interface TestAsStudentResponse {
  interaction_id: string;
  question_id?: string;
  question_title?: string;
  question_body?: string;
  student_prompt?: string;
  tutor_response: string;
  tutoring_stage: string;
  stage_is_ceiling: boolean;
  adaptive_response_decision: AdaptiveResponseDecision;
  intent_analysis: IntentAnalysis;
  policy_decision: PolicyDecision;
  performance: PerformanceMetadata;
  warnings: ApiPolicyWarning[];
  effective_help_level: HelpLevel;
  applied_help_level: HelpLevel;
  selected_provider?: string | null;
  selected_model?: string | null;
  reasoning_effort_used?: string | null;
  max_output_tokens?: number | null;
  llm_calls_used?: number;
  skipped_llm?: boolean;
  skip_reason?: string | null;
  estimated_input_tokens?: number | null;
  estimated_output_tokens?: number | null;
  latency_ms?: number | null;
  downgraded: boolean;
  downgrade_reason?: string | null;
  answer_seeking_count_current_request?: number;
  answer_seeking_count_recent?: number;
  violation_prevented: boolean;
  violation_reason?: string | null;
  concise_response_required?: boolean;
  disclosure_limits?: Record<string, unknown>;
  voice_quality?: VoiceQualityMetadata;
  file_search_used?: boolean;
  file_search_results_count?: number;
  citations?: Citation[];
}
