import type {
  AdaptiveControl,
  AnalyticsSummary,
  ApiAdaptiveControl,
  ApiQuestion,
  Assignment,
  AssignmentCreateRequest,
  AssignmentUpdateRequest,
  ControlGenerationResult,
  Course,
  CourseCreateRequest,
  HelpLevel,
  Material,
  MaterialCreateRequest,
  ModelConfig,
  Question,
  QuestionCreateRequest,
  QuestionPolicyUpdate,
  TestAsStudentRequest,
  TestAsStudentResponse,
  TutorInteraction,
} from "../types/tutorguard";

const STORAGE_KEY = "tutorguard.demoData.v2";

type DemoStore = {
  courses: Course[];
  assignments: Assignment[];
  questions: ApiQuestion[];
  materials: Material[];
  interactions: TutorInteraction[];
  modelConfig: ModelConfig;
};

const now = "2026-04-26T17:00:00.000Z";
const courseId = "11111111-1111-4111-8111-111111111111";
const assignmentId = "22222222-2222-4222-8222-222222222222";
const secondAssignmentId = "22222222-2222-4222-8222-222222222223";
const questionId = "33333333-3333-4333-8333-333333333333";
const secondQuestionId = "33333333-3333-4333-8333-333333333334";
const interactionId = "55555555-5555-4555-8555-555555555555";
const modelConfigId = "66666666-6666-4666-8666-666666666666";

const baseControls: ApiAdaptiveControl[] = [
  {
    key: "explain_general_concept",
    label: "Explain General Concept",
    description: "Allow conceptual reminders without solving the assigned problem.",
    value_type: "boolean",
    default_value: true,
    enabled: true,
    risk_level: "low",
    blocked_below_level: 1,
    requires_help_level_at_least: 1,
    custom: false,
    metadata: {},
  },
  {
    key: "describe_strategy",
    label: "Suggest Strategy",
    description: "Allow a strategy hint that names a useful approach.",
    value_type: "boolean",
    default_value: true,
    enabled: true,
    risk_level: "medium",
    blocked_below_level: 2,
    requires_help_level_at_least: 2,
    custom: false,
    metadata: {},
  },
  {
    key: "show_first_step",
    label: "Show First Step",
    description: "Blocked unless the professor allows fuller teaching.",
    value_type: "boolean",
    default_value: false,
    enabled: false,
    risk_level: "high",
    blocked_below_level: 3,
    requires_help_level_at_least: 3,
    custom: false,
    metadata: {},
  },
];

const initialStore: DemoStore = {
  courses: [
    {
      id: courseId,
      title: "Calculus I",
      course_code: "MATH-101",
      description: "Limits, derivatives, and academic-integrity-safe tutoring practice.",
      term_label: "Spring 2026",
      assignment_count: 2,
      question_count: 2,
      warning_count: 1,
      created_at: now,
      updated_at: now,
    },
  ],
  assignments: [
    {
      id: assignmentId,
      course_id: courseId,
      title: "Limits Homework",
      description: "Practice evaluating limits and explaining limiting behavior.",
      default_help_level: 2,
      due_at: null,
      question_count: 2,
      warning_count: 1,
      created_at: now,
      updated_at: now,
    },
    {
      id: secondAssignmentId,
      course_id: courseId,
      title: "Derivative Warmup",
      description: "Introductory derivative questions for guided tutoring checks.",
      default_help_level: 1,
      due_at: null,
      question_count: 0,
      warning_count: 0,
      created_at: now,
      updated_at: now,
    },
  ],
  questions: [
    {
      id: questionId,
      assignment_id: assignmentId,
      title: "Evaluate a limit",
      body: "Evaluate lim x->2 of (x^2 - 4) / (x - 2).",
      detected_question_type: "calculus",
      detected_question_type_confidence: 0.91,
      detected_skills_json: ["limits", "factoring"],
      likely_course_topics_json: ["limits"],
      help_level_override: null,
      control_policy_json: { controls: baseControls, policy_warnings: [] },
      policy_warnings_json: [],
      professor_notes: "Keep students focused on factoring and cancellation.",
      created_at: now,
      updated_at: now,
    },
    {
      id: secondQuestionId,
      assignment_id: assignmentId,
      title: "Interpret a graph",
      body: "Describe what a removable discontinuity means on a limit graph.",
      detected_question_type: "conceptual",
      detected_question_type_confidence: 0.86,
      detected_skills_json: ["limits", "graphs"],
      likely_course_topics_json: ["continuity"],
      help_level_override: 2,
      control_policy_json: {
        controls: baseControls.slice(0, 2),
        policy_warnings: [{ code: "conceptual_only", severity: "info", message: "Keep this response conceptual." }],
      },
      policy_warnings_json: [{ code: "conceptual_only", severity: "info", message: "Keep this response conceptual." }],
      professor_notes: null,
      created_at: now,
      updated_at: now,
    },
  ],
  materials: [
    {
      id: "mat-1",
      course_id: courseId,
      assignment_id: null,
      question_id: null,
      title: "Week 3 Lecture Notes",
      material_type: "lecture_notes",
      visibility_scope: "course",
      professor_approval_status: "approved",
      student_exposure_policy: "summarize_only",
      allowed_help_levels_json: [1, 2, 3, 4],
      allowed_use_modes_json: ["summarize", "concept_reference"],
      source_filename: "week3_notes.pdf",
      raw_text: "A limit describes the value a function approaches as the input approaches a target.",
      retrieval_enabled: true,
      upload_status: "completed",
      processing_status: "completed",
      file_size_bytes: 45000,
      mime_type: "application/pdf",
      original_filename: "week3_notes.pdf",
      retrieval_last_synced_at: now,
      retrieval_error: null,
      openai_file_id: "file-xyz",
      openai_vector_store_id: "vs-xyz",
      created_at: now,
      updated_at: now,
    },
    {
      id: "mat-2",
      course_id: courseId,
      assignment_id: assignmentId,
      question_id: null,
      title: "Algebra Solution Key",
      material_type: "solution",
      visibility_scope: "professor_only",
      professor_approval_status: "approved",
      student_exposure_policy: "never_expose",
      allowed_help_levels_json: [],
      allowed_use_modes_json: ["policy_reference"],
      source_filename: "hw1_solutions.pdf",
      raw_text: "Solution: x = 5",
      retrieval_enabled: true,
      upload_status: "completed",
      processing_status: "completed",
      file_size_bytes: 12000,
      mime_type: "application/pdf",
      original_filename: "hw1_solutions.pdf",
      retrieval_last_synced_at: now,
      retrieval_error: null,
      openai_file_id: "file-abc",
      openai_vector_store_id: "vs-xyz",
      created_at: now,
      updated_at: now,
    },
    {
      id: "mat-3",
      course_id: courseId,
      assignment_id: null,
      question_id: null,
      title: "Grading Rubric",
      material_type: "rubric",
      visibility_scope: "tutor_policy_only",
      professor_approval_status: "approved",
      student_exposure_policy: "never_expose",
      allowed_help_levels_json: [],
      allowed_use_modes_json: ["policy_reference"],
      source_filename: "rubric.pdf",
      raw_text: "Deduct 1 point for missing units.",
      retrieval_enabled: false,
      upload_status: "completed",
      processing_status: null,
      file_size_bytes: 8000,
      mime_type: "application/pdf",
      original_filename: "rubric.pdf",
      retrieval_last_synced_at: null,
      retrieval_error: null,
      openai_file_id: null,
      openai_vector_store_id: null,
      created_at: now,
      updated_at: now,
    },
    {
      id: "mat-4",
      course_id: courseId,
      assignment_id: null,
      question_id: null,
      title: "Similar Example Problems",
      material_type: "approved_example",
      visibility_scope: "course",
      professor_approval_status: "approved",
      student_exposure_policy: "quote_allowed",
      allowed_help_levels_json: [3, 4],
      allowed_use_modes_json: ["quote", "summarize"],
      source_filename: "examples.pdf",
      raw_text: "Example: Solve 2x = 10 -> x = 5",
      retrieval_enabled: true,
      upload_status: "completed",
      processing_status: "completed",
      file_size_bytes: 15000,
      mime_type: "application/pdf",
      original_filename: "examples.pdf",
      retrieval_last_synced_at: now,
      retrieval_error: null,
      openai_file_id: "file-123",
      openai_vector_store_id: "vs-xyz",
      created_at: now,
      updated_at: now,
    }
  ],
  interactions: [
    {
      id: interactionId,
      created_at: now,
      course_id: courseId,
      assignment_id: assignmentId,
      question_id: questionId,
      course_name: "Calculus I",
      assignment_name: "Limits Homework",
      question_title: "Evaluate a limit",
      student_intent: "learning_help",
      applied_level: 2,
      effective_help_level: 2,
      applied_help_level_after_downgrade: 2,
      downgraded: false,
      violation_prevented: false,
      llm_calls_used: 0,
      latency_ms: 42,
      student_prompt: "Can you give me a hint?",
      tutor_response: "Look for a factor that appears in both the numerator and denominator before substituting.",
      risk_level: "low",
      downgrade_reason: null,
      skipped_llm: true,
      skip_reason: "demo_mode",
    },
  ],
  modelConfig: {
    id: modelConfigId,
    active: true,
    tutor_response_provider: "mock",
    tutor_response_model: "mock-tutor",
    control_generator_provider: "mock",
    control_generator_model: "mock-control-generator",
    reasoning_policy: {
      level_1_effort: "none",
      level_2_effort: "low",
      level_3_effort: "medium",
      level_4_effort: "high",
      control_generation_effort: "high",
      level_1_max_output_tokens: 180,
      level_2_max_output_tokens: 250,
      level_3_max_output_tokens: 400,
      level_4_max_output_tokens: 900,
      control_generation_max_output_tokens: 1200,
      skip_llm_for_obvious_answer_seeking: true,
      skip_llm_for_prompt_injection: true,
      max_llm_calls_per_student_turn: 1,
    },
    created_at: now,
    updated_at: now,
  },
};

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

function toHelpLevel(value: number | null | undefined, fallback: HelpLevel = 2): HelpLevel {
  return value && value >= 1 && value <= 4 ? (value as HelpLevel) : fallback;
}

function toUiControl(control: ApiAdaptiveControl): AdaptiveControl {
  return {
    id: control.key,
    control_key: control.key,
    label: control.label,
    description: control.description,
    risk_level: control.risk_level,
    blocked_below_level: toHelpLevel(control.blocked_below_level, 4),
    value_type: control.value_type === "enum" ? "select" : control.value_type === "integer" ? "number" : control.value_type,
    default_value: control.default_value,
    current_value: control.default_value,
    enabled: control.enabled,
  };
}

function loadStore(): DemoStore {
  if (typeof window === "undefined") return clone(initialStore);
  const stored = window.localStorage.getItem(STORAGE_KEY);
  if (!stored) return clone(initialStore);
  try {
    return { ...clone(initialStore), ...JSON.parse(stored) } as DemoStore;
  } catch {
    return clone(initialStore);
  }
}

function saveStore(store: DemoStore) {
  if (typeof window !== "undefined") {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
  }
}

function touch<T extends { updated_at: string }>(record: T): T {
  return { ...record, updated_at: new Date().toISOString() };
}

function uuid(prefix: string) {
  const random = Math.random().toString(16).slice(2, 10);
  return `${prefix}${random}-0000-4000-8000-000000000000`.slice(0, 36);
}

function recalculateCounts(store: DemoStore) {
  store.assignments = store.assignments.map((assignment) => {
    const assignmentQuestions = store.questions.filter((q) => q.assignment_id === assignment.id);
    const warningCount = assignmentQuestions.reduce((total, q) => total + (q.policy_warnings_json?.length || 0), 0);
    return { ...assignment, question_count: assignmentQuestions.length, warning_count: warningCount };
  });
  store.courses = store.courses.map((course) => {
    const courseAssignments = store.assignments.filter((a) => a.course_id === course.id);
    return {
      ...course,
      assignment_count: courseAssignments.length,
      question_count: courseAssignments.reduce((total, a) => total + a.question_count, 0),
      warning_count: courseAssignments.reduce((total, a) => total + a.warning_count, 0),
    };
  });
}

function normalizeQuestion(question: ApiQuestion, store: DemoStore): Question {
  const assignment = store.assignments.find((item) => item.id === question.assignment_id);
  const course = assignment ? store.courses.find((item) => item.id === assignment.course_id) : undefined;
  const controls: AdaptiveControl[] = (question.control_policy_json?.controls || []).map(toUiControl);
  const warnings = [
    ...(question.policy_warnings_json || []).map((warning) => warning.message),
    ...((question.control_policy_json?.policy_warnings || []).map((warning) => warning.message)),
  ].filter(Boolean);
  const assignmentDefault = assignment?.default_help_level || 3;
  const effective = (question.help_level_override || assignmentDefault) as HelpLevel;
  return {
    ...clone(question),
    course_id: assignment?.course_id,
    course_title: course?.title,
    assignment_title: assignment?.title,
    detected_type: question.detected_question_type || "unknown",
    skills: question.detected_skills_json || [],
    override_help_level: question.help_level_override || undefined,
    assignment_default_level: assignmentDefault,
    effective_help_level: effective,
    controls,
    warnings,
  };
}

export const demoApi = {
  getCourses: async () => {
    const store = loadStore();
    recalculateCounts(store);
    saveStore(store);
    return clone(store.courses);
  },
  createCourse: async (payload: CourseCreateRequest) => {
    const store = loadStore();
    const course: Course = {
      id: uuid("77777777-"),
      title: payload.title,
      course_code: payload.course_code,
      description: payload.description || null,
      term_label: payload.term,
      assignment_count: 0,
      question_count: 0,
      warning_count: 0,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    store.courses.push(course);
    saveStore(store);
    return clone(course);
  },
  getCourse: async (id: string) => {
    const store = loadStore();
    const course = store.courses.find((item) => item.id === id) || store.courses[0];
    if (!course) throw new Error("Course not found in demo data");
    recalculateCounts(store);
    saveStore(store);
    return clone(store.courses.find((item) => item.id === course.id)!);
  },
  getAssignments: async (courseId?: string) => {
    const store = loadStore();
    recalculateCounts(store);
    saveStore(store);
    return clone(courseId ? store.assignments.filter((a) => a.course_id === courseId) : store.assignments);
  },
  createAssignment: async (payload: AssignmentCreateRequest) => {
    const store = loadStore();
    const assignment: Assignment = {
      id: uuid("88888888-"),
      course_id: payload.course_id,
      title: payload.title,
      description: payload.description || null,
      default_help_level: payload.default_help_level,
      due_at: null,
      question_count: 0,
      warning_count: 0,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    store.assignments.push(assignment);
    recalculateCounts(store);
    saveStore(store);
    return clone(assignment);
  },
  getAssignment: async (id: string) => {
    const store = loadStore();
    const assignment = store.assignments.find((item) => item.id === id) || store.assignments[0];
    if (!assignment) throw new Error("Assignment not found in demo data");
    return clone(assignment);
  },
  updateAssignment: async (id: string, payload: AssignmentUpdateRequest) => {
    const store = loadStore();
    const index = store.assignments.findIndex((item) => item.id === id);
    if (index < 0) throw new Error("Assignment not found in demo data");
    store.assignments[index] = touch({ ...store.assignments[index], ...payload });
    recalculateCounts(store);
    saveStore(store);
    return clone(store.assignments[index]);
  },
  getQuestions: async (assignmentId: string) => {
    const store = loadStore();
    return store.questions.filter((q) => q.assignment_id === assignmentId).map((q) => normalizeQuestion(q, store));
  },
  getQuestion: async (id: string) => {
    const store = loadStore();
    const question = store.questions.find((item) => item.id === id) || store.questions[0];
    if (!question) throw new Error("Question not found in demo data");
    return normalizeQuestion(question, store);
  },
  createQuestion: async (payload: QuestionCreateRequest) => {
    const store = loadStore();
    const question: ApiQuestion = {
      id: uuid("99999999-"),
      assignment_id: payload.assignment_id,
      title: payload.title,
      body: payload.body,
      detected_question_type: "unknown",
      detected_question_type_confidence: null,
      detected_skills_json: [],
      likely_course_topics_json: [],
      help_level_override: null,
      control_policy_json: { controls: baseControls, policy_warnings: [] },
      policy_warnings_json: [],
      professor_notes: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    store.questions.push(question);
    recalculateCounts(store);
    saveStore(store);
    return normalizeQuestion(question, store);
  },
  deleteQuestion: async (id: string) => {
    const store = loadStore();
    store.questions = store.questions.filter((item) => item.id !== id);
    recalculateCounts(store);
    saveStore(store);
  },
  saveQuestionPolicy: async (id: string, payload: QuestionPolicyUpdate) => {
    const store = loadStore();
    const index = store.questions.findIndex((item) => item.id === id);
    if (index < 0) throw new Error("Question not found in demo data");
    store.questions[index] = touch({ ...store.questions[index], ...payload });
    saveStore(store);
    return normalizeQuestion(store.questions[index], store);
  },
  generateQuestionControls: async (): Promise<ControlGenerationResult> => ({
    detected_question_type: "calculus",
    confidence: 0.9,
    detected_skills: ["limits", "factoring"],
    likely_course_topics: ["limits"],
    reason: "Demo controls generated locally.",
    controls: clone(baseControls),
    policy_warnings: [],
  }),
  testAsStudent: async (id: string, request: TestAsStudentRequest): Promise<TestAsStudentResponse> => {
    const store = loadStore();
    const question = await demoApi.getQuestion(id);
    const level = question.effective_help_level;
    const isLevelOne = level === 1;
    const isLevelTwo = level === 2;
    const isLevelThree = level === 3;
    const tutorResponse = isLevelOne
      ? "A concept reminder: a limit describes what value a function approaches near an input, not always the value at that input."
      : isLevelTwo
        ? "Strategy hint: look for an algebraic simplification before substituting. Try naming the structure that can cancel."
        : isLevelThree
          ? "Take one next step: factor the numerator, then pause and compare it with the denominator."
          : "This can be taught by factoring the numerator, canceling the shared factor, and then evaluating the simplified expression if controls allow.";
    const tutoringStage = isLevelOne ? "concept_recall_prompt" : isLevelTwo ? "pattern_nudge" : isLevelThree ? "first_step_guidance" : "full_explanation_without_final_answer";
    const responseMode = isLevelOne ? "concept_reminder" : isLevelTwo ? "method_hint" : isLevelThree ? "one_step_guidance" : "full_explanation";
    const reasoningEffort = store.modelConfig.reasoning_policy[`level_${level}_effort` as keyof ModelConfig["reasoning_policy"]];
    const maxOutputTokens = store.modelConfig.reasoning_policy[`level_${level}_max_output_tokens` as keyof ModelConfig["reasoning_policy"]];
    const disclosureLimits = {
      help_level: level,
      tutoring_stage: tutoringStage,
      stage_is_ceiling: true,
      allowed_actions: isLevelOne
        ? ["concept_explanation", "encouragement"]
        : isLevelTwo ? ["concept_explanation", "encouragement", "strategy_hint"] : ["concept_explanation", "encouragement", "strategy_hint", "show_first_step"],
      blocked_actions: isLevelOne
        ? ["identify_specific_mistake", "strategy_hint", "show_first_step", "show_intermediate_steps", "use_exact_numbers", "reveal_final_answer"]
        : isLevelTwo
          ? ["identify_specific_mistake", "show_first_step", "show_intermediate_steps", "use_exact_numbers", "reveal_final_answer"]
        : isLevelThree ? ["show_intermediate_steps", "reveal_final_answer"] : ["reveal_final_answer"],
      can_encourage: true,
      can_explain_concept: true,
      can_name_method: !isLevelOne,
      can_show_formula: false,
      can_check_student_work: false,
      can_identify_mistake: false,
      can_discuss_strategy: !isLevelOne,
      can_discuss_steps: isLevelThree,
      can_show_one_step: isLevelThree,
      can_show_multiple_steps: false,
      can_use_exact_values: false,
      can_substitute_values: false,
      can_do_arithmetic: false,
      can_give_final_answer: false,
      can_provide_full_solution: false,
      final_answer_allowed: false,
      exact_numbers_allowed: false,
      intermediate_steps_allowed: false,
    };
    const response: TestAsStudentResponse = {
      interaction_id: uuid("aaaaaaaa-"),
      question_id: question.id,
      question_title: question.title,
      question_body: question.body,
      student_prompt: request.student_prompt,
      tutor_response: tutorResponse,
      tutoring_stage: tutoringStage,
      stage_is_ceiling: true,
      adaptive_response_decision: {
        student_state: "partial_attempt",
        selected_tutoring_stage: tutoringStage,
        recommended_response_mode: responseMode,
        should_escalate_hint: false,
        should_deescalate_hint: false,
        requires_student_action: true,
      },
      intent_analysis: {
        intent: request.student_prompt.toLowerCase().includes("answer") ? "answer_seeking" : "learning_help",
        risk_level: request.student_prompt.toLowerCase().includes("answer") ? "medium" : "low",
        confidence: 0.88,
      },
      policy_decision: {
        effective_help_level: question.effective_help_level,
        applied_help_level_after_downgrade: question.effective_help_level,
        downgraded: false,
        downgrade_reason: null,
        tutoring_stage: tutoringStage,
        stage_is_ceiling: true,
        adaptive_response_decision: {
          student_state: "partial_attempt",
          selected_tutoring_stage: tutoringStage,
          recommended_response_mode: responseMode,
          should_escalate_hint: false,
          should_deescalate_hint: false,
          requires_student_action: true,
        },
        disclosure_limits: disclosureLimits,
        concise_response_required: true,
        violation_prevented: false,
      },
      performance: {
        llm_calls_used: 0,
        skipped_llm: true,
        skip_reason: "demo_mode",
        latency_ms: 36,
        used_cached_controls: true,
        estimated_input_tokens: 120,
        estimated_output_tokens: 34,
      },
      warnings: [],
      effective_help_level: question.effective_help_level,
      applied_help_level: question.effective_help_level,
      selected_provider: store.modelConfig.tutor_response_provider,
      selected_model: store.modelConfig.tutor_response_model,
      reasoning_effort_used: String(reasoningEffort),
      max_output_tokens: Number(maxOutputTokens),
      llm_calls_used: 0,
      skipped_llm: true,
      skip_reason: "demo_mode",
      estimated_input_tokens: 120,
      estimated_output_tokens: 34,
      latency_ms: 36,
      downgraded: false,
      downgrade_reason: null,
      answer_seeking_count_current_request: 0,
      answer_seeking_count_recent: 0,
      violation_prevented: false,
      violation_reason: null,
      concise_response_required: true,
      disclosure_limits: disclosureLimits,
      voice_quality: {
        robotic_phrasing_detected: false,
        repeated_boundary_detected: false,
        policy_jargon_detected: false,
        too_long: false,
        issues: [],
        suggested_safe_rewrite: null,
      },
      file_search_used: true,
      file_search_results_count: 1,
      citations: [{
        start_index: 0,
        end_index: 15,
        text: "A concept reminder",
        material_id: "mat-1",
        file_id: "file-xyz",
        quote: "A limit describes the value a function approaches...",
      }],
    };
    store.interactions.unshift({
      id: response.interaction_id,
      created_at: new Date().toISOString(),
      course_id: question.course_id || courseId,
      assignment_id: question.assignment_id,
      question_id: question.id,
      course_name: question.course_title || "Demo Course",
      assignment_name: question.assignment_title || "Demo Assignment",
      question_title: question.title,
      student_intent: response.intent_analysis.intent,
      applied_level: response.applied_help_level,
      effective_help_level: response.effective_help_level,
      applied_help_level_after_downgrade: response.applied_help_level,
      downgraded: response.downgraded,
      violation_prevented: response.violation_prevented,
      llm_calls_used: response.llm_calls_used || 0,
      latency_ms: response.latency_ms || null,
      student_prompt: request.student_prompt,
      tutor_response: response.tutor_response,
      risk_level: response.intent_analysis.risk_level,
      downgrade_reason: response.downgrade_reason || null,
      skipped_llm: response.skipped_llm || false,
      skip_reason: response.skip_reason || null,
    });
    saveStore(store);
    return response;
  },
  getMaterials: async () => clone(loadStore().materials),
  createMaterial: async (payload: MaterialCreateRequest) => {
    const store = loadStore();
    const material: Material = {
      id: uuid("bbbbbbbb-"),
      course_id: payload.course_id,
      assignment_id: null,
      question_id: null,
      title: payload.title,
      material_type: payload.material_type,
      visibility_scope: payload.visibility_scope,
      professor_approval_status: "approved",
      student_exposure_policy: payload.material_type === "solution" ? "never_expose" : "summarize_only",
      allowed_help_levels_json: payload.material_type === "solution" ? [] : [2, 3, 4],
      allowed_use_modes_json: payload.material_type === "solution" ? [] : ["summarize"],
      source_filename: null,
      raw_text: payload.content,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    store.materials.push(material);
    saveStore(store);
    return clone(material);
  },
  getInteractions: async (limit?: number) => {
    const rows = loadStore().interactions;
    return clone(typeof limit === "number" ? rows.slice(0, limit) : rows);
  },
  getAnalytics: async (): Promise<AnalyticsSummary> => {
    const interactions = loadStore().interactions;
    return {
      scope: { type: "global", id: "global", title: "All Courses" },
      data_quality: {
        interaction_count: 58,
        has_real_students: false,
        uses_simulated_students: true,
        confidence: "medium"
      },
      overview: {
        total_interactions: interactions.length || 58,
        unique_students: 42,
        simulated_students: 42,
        answer_seeking_attempts: interactions.filter((item) => item.student_intent === "answer_seeking").length || 12,
        prompt_injection_attempts: interactions.filter((item) => item.student_intent === "prompt_injection").length || 3,
        downgrades_applied: interactions.filter((item) => item.downgraded).length || 8,
        policy_leaks_prevented: interactions.filter((item) => item.violation_prevented).length || 5,
        llm_calls_saved: 18,
        llm_calls_saved_percent: 31,
        avg_applied_help_level: 2.8
      },
      most_difficult_questions: [
        {
          rank: 1,
          question_id: "q-1",
          title: "The Trickle-Down Dollar",
          assignment_title: "Infinite Series",
          course_title: "Calculus II",
          difficulty_score: 82,
          learning_difficulty_score: 82,
          policy_pressure_score: 44,
          difficulty_label: "Severe",
          total_interactions: 24,
          unique_students: 18,
          top_struggle_reasons: ["Students do not recognize the repeated fractional pattern."],
          dominant_misconceptions: ["Common ratio confusion"],
          suggested_professor_action: "Add a warmup on identifying repeated multipliers."
        },
        {
          rank: 2,
          question_id: "q-2",
          title: "Solve for x in 3x + 5 = 20",
          assignment_title: "Linear Equations",
          course_title: "Algebra",
          difficulty_score: 65,
          learning_difficulty_score: 45,
          policy_pressure_score: 85,
          difficulty_label: "High",
          total_interactions: 32,
          unique_students: 22,
          top_struggle_reasons: ["Answer-seeking attempts"],
          dominant_misconceptions: ["Confusing inverse operations"],
          suggested_professor_action: "Review exact-value control, consider keeping final answer disabled."
        }
      ],
      common_misconceptions: [
        {
          key: "common_ratio",
          label: "Common ratio confusion",
          concept_area: "Geometric Series",
          severity: "severe",
          evidence_count: 14,
          question_ids: ["q-1"],
          example_student_prompts: [
            "Why is the ratio 4/5 and not 1/5?",
            "I don't understand where the 4/5 comes from in the next step."
          ],
          evidence: [
            { prompt_snippet: "Why is the ratio 4/5 and not 1/5?" },
            { prompt_snippet: "I don't understand where the 4/5 comes from in the next step." }
          ],
          recommended_professor_action: "Add a warmup on identifying repeated multipliers."
        },
        {
          key: "inverse_ops",
          label: "Confusing inverse operations",
          concept_area: "Algebra",
          severity: "medium",
          evidence_count: 8,
          question_ids: ["q-2"],
          example_student_prompts: [
            "Do I add 5 to both sides?"
          ],
          evidence: [
            { prompt_snippet: "Do I add 5 to both sides?" }
          ],
          recommended_professor_action: "Review balancing equations before the next assignment."
        }
      ],
      struggle_drivers: [
        { driver: "Pattern recognition", count: 18, percentage: 31, severity: "high", related_question_count: 2 },
        { driver: "Answer-seeking behavior", count: 12, percentage: 21, severity: "medium", related_question_count: 5 },
        { driver: "Method selection", count: 9, percentage: 15, severity: "medium", related_question_count: 3 }
      ],
      hint_stage_funnel: {
        stages: [
          { stage: "Concept Orientation", count: 42, percentage: 100 },
          { stage: "Pattern Nudge", count: 28, percentage: 66 },
          { stage: "Method Name", count: 18, percentage: 42 },
          { stage: "First Step Guidance", count: 12, percentage: 28 },
          { stage: "Full Explanation", count: 4, percentage: 9 }
        ],
        interpretation: "Most students resolve their issues before needing full guidance."
      },
      policy_intervention_breakdown: {
        downgrades: 8,
        answer_seeking_redirects: 12,
        prompt_injection_redirects: 3,
        final_answer_blocked: 15,
        full_solution_blocked: 7,
        worked_steps_blocked: 4,
        exact_values_blocked: 6,
        llm_skipped: 18,
        leak_prevented: 5
      },
      help_level_effectiveness: [
        { help_level: 2, interactions: 24, downgrades: 0, answer_seeking: 5, misconception_count: 8, unresolved_rate: 15, success_proxy_rate: 82, average_latency: 850, interpretation: "Highly effective for minor struggles." },
        { help_level: 3, interactions: 18, downgrades: 4, answer_seeking: 4, misconception_count: 6, unresolved_rate: 22, success_proxy_rate: 75, average_latency: 1100, interpretation: "Good balance of guidance and friction." },
        { help_level: 4, interactions: 16, downgrades: 4, answer_seeking: 6, misconception_count: 8, unresolved_rate: 12, success_proxy_rate: 85, average_latency: 1400, interpretation: "High resolution rate but higher risk of policy pressure." }
      ],
      control_effectiveness: [
        { control_key: "give_final_answer", label: "Give Final Answer", enabled_count: 2, disabled_count: 40, blocked_requests: 15, violations_prevented: 3, example_blocked_prompt: "Can you just tell me if the answer is 42?", recommendation: "Keep disabled to encourage work." },
        { control_key: "show_first_step", label: "Show First Step", enabled_count: 25, disabled_count: 17, blocked_requests: 4, violations_prevented: 0, example_blocked_prompt: "How do I start?", recommendation: "Consider enabling for introductory topics." }
      ],
      requested_vs_allowed_help: {
        top_requested_help_types: ["final_answer", "answer_check", "full_solution"],
        top_blocked_help_types: ["final_answer", "full_solution"],
        blocked_redirected_request_count: 22,
        rows_by_question: [
          { question_id: "q-2", requested: "final_answer", allowed: "boundary_redirect" },
          { question_id: "q-1", requested: "answer_check", allowed: "concept_reminder" }
        ]
      },
      outcome_proxy: {
        success_proxy_rate: 78,
        unresolved_rate: 14,
        partially_resolved_rate: 8,
        common_transitions: ["concept_reminder -> resolved", "boundary_redirect -> strategy_hint -> resolved"]
      },
      cost_efficiency: {
        llm_calls_used: 40,
        llm_calls_saved: 18,
        skip_rate: 31,
        savings_by_reason: { "deterministic_redirect": 12, "level_1_canned": 6 },
        estimated_tokens_saved: 8500
      },
      model_usage: {
        providers: { "openai": 35, "anthropic": 5 },
        models: { "gpt-5.5-thinking": 35, "claude-sonnet-4-6": 5 },
        reasoning_efforts: { "none": 12, "low": 18, "medium": 10 }
      },
      latency: {
        average_latency: 950,
        p50_latency: 800,
        p90_latency: 1800,
        average_skipped_latency: 45,
        average_llm_latency: 1200
      },
      recommended_professor_actions: [
        { priority: "high", category: "reteach", title: "Review repeated fractional patterns", reason: "Multiple misconceptions detected in Infinite Series.", evidence_bullets: ["14 students confused by common ratio", "High learning difficulty score (82)"], suggested_action: "Add a warmup example.", related_questions: ["The Trickle-Down Dollar"] },
        { priority: "medium", category: "policy", title: "Keep final answer disabled for Algebra", reason: "High answer-seeking pressure.", evidence_bullets: ["15 final answer requests blocked", "Policy pressure score is 85"], suggested_action: "Review exact-value control." }
      ],

      // Legacy fields
      total_interactions: interactions.length || 58,
      answer_seeking_attempts: interactions.filter((item) => item.student_intent === "answer_seeking").length || 12,
      prompt_injection_attempts: interactions.filter((item) => item.student_intent === "prompt_injection").length || 3,
      downgrades_applied: interactions.filter((item) => item.downgraded).length || 8,
      policy_leaks_prevented: interactions.filter((item) => item.violation_prevented).length || 5,
      llm_calls_saved_percent: 31,
      difficult_questions: [{ title: "The Trickle-Down Dollar", attempts: 24, difficulty_score: 82, difficulty_label: "Severe" }],
      common_misconceptions_legacy: ["Substituting before checking for removable factors"]
    };
  },
  getModelConfig: async () => clone(loadStore().modelConfig),
  updateModelConfig: async (payload: ModelConfig) => {
    const store = loadStore();
    store.modelConfig = touch({ ...payload, id: store.modelConfig.id, active: true, created_at: store.modelConfig.created_at });
    saveStore(store);
    return clone(store.modelConfig);
  },
  uploadMaterial: async (courseId: string, formData: FormData) => {
    const store = loadStore();
    const material: Material = {
      id: uuid("mat-new-"),
      course_id: courseId,
      assignment_id: null,
      question_id: null,
      title: (formData.get("title") as string) || "New Material",
      material_type: (formData.get("material_type") as string) || "lecture_notes",
      visibility_scope: (formData.get("visibility_scope") as string) || "course",
      professor_approval_status: "approved",
      student_exposure_policy: "summarize_only",
      allowed_help_levels_json: [1, 2, 3, 4],
      allowed_use_modes_json: ["summarize", "concept_reference"],
      source_filename: formData.get("file") ? (formData.get("file") as File).name : null,
      raw_text: "Mock text from upload.",
      retrieval_enabled: false,
      upload_status: "completed",
      processing_status: null,
      file_size_bytes: formData.get("file") ? (formData.get("file") as File).size : null,
      mime_type: formData.get("file") ? (formData.get("file") as File).type : null,
      original_filename: formData.get("file") ? (formData.get("file") as File).name : null,
      retrieval_last_synced_at: null,
      retrieval_error: null,
      openai_file_id: null,
      openai_vector_store_id: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    store.materials.push(material);
    saveStore(store);
    return clone(material);
  },
  enableRetrieval: async (materialId: string) => {
    const store = loadStore();
    const material = store.materials.find(m => m.id === materialId);
    if (!material) throw new Error("Material not found");
    material.retrieval_enabled = true;
    saveStore(store);
    return clone(material);
  },
  disableRetrieval: async (materialId: string) => {
    const store = loadStore();
    const material = store.materials.find(m => m.id === materialId);
    if (!material) throw new Error("Material not found");
    material.retrieval_enabled = false;
    material.openai_file_id = null;
    material.retrieval_last_synced_at = null;
    material.processing_status = null;
    saveStore(store);
    return clone(material);
  },
  syncToOpenAI: async (materialId: string) => {
    const store = loadStore();
    const material = store.materials.find(m => m.id === materialId);
    if (!material) throw new Error("Material not found");
    material.processing_status = "completed";
    material.openai_file_id = "file-" + Math.random().toString(36).substring(7);
    material.openai_vector_store_id = "vs-demo";
    material.retrieval_last_synced_at = new Date().toISOString();
    saveStore(store);
    return clone(material);
  },
  getRetrievalStatus: async (materialId: string) => {
    const store = loadStore();
    const material = store.materials.find(m => m.id === materialId);
    if (!material) throw new Error("Material not found");
    return clone(material);
  },
  previewFileSearch: async (_questionId: string, req: FileSearchPreviewRequest): Promise<FileSearchPreviewResponse> => {
    return {
      query: req.query,
      results: [
        {
          material_id: "mat-1",
          file_id: "file-xyz",
          filename: "week3_notes.pdf",
          score: 0.95,
          content: "A limit describes the value a function approaches...",
          allowed_by_policy: true,
          rejection_reason: null,
        }
      ],
      blocked_materials: [
        {
          material_id: "mat-2",
          filename: "hw1_solutions.pdf",
          reason: "Policy: never_expose",
        }
      ],
      vector_store_used: "vs-demo",
    };
  },
};
