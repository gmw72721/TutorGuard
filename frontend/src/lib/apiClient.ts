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
  FileSearchPreviewRequest,
  FileSearchPreviewResponse
} from '../types/tutorguard';
import { demoApi } from './demoData';

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
).replace(/\/$/, '');
export const DEMO_MODE = String(import.meta.env.VITE_DEMO_MODE || '').toLowerCase() === 'true';

type DataModeSnapshot = {
  usingDemoData: boolean;
  explicitDemoMode: boolean;
  reason: string | null;
};

const dataModeListeners = new Set<() => void>();
let dataModeSnapshot: DataModeSnapshot = {
  usingDemoData: DEMO_MODE,
  explicitDemoMode: DEMO_MODE,
  reason: DEMO_MODE ? 'Demo mode is enabled with VITE_DEMO_MODE=true.' : null,
};

function setDataMode(next: DataModeSnapshot) {
  const changed =
    next.usingDemoData !== dataModeSnapshot.usingDemoData ||
    next.explicitDemoMode !== dataModeSnapshot.explicitDemoMode ||
    next.reason !== dataModeSnapshot.reason;
  dataModeSnapshot = next;
  if (changed) {
    dataModeListeners.forEach((listener) => listener());
  }
}

function describeFallback(error: unknown) {
  if (error instanceof Error) {
    return `Backend unavailable; showing demo data. ${error.message}`;
  }
  return 'Backend unavailable; showing demo data.';
}

async function withDemoFallback<T>(
  backendCall: () => Promise<T>,
  demoCall: () => Promise<T>,
  localMutation = false,
): Promise<T> {
  if (DEMO_MODE) {
    setDataMode({
      usingDemoData: true,
      explicitDemoMode: true,
      reason: localMutation
        ? 'Saved locally in demo mode. No backend request was made.'
        : 'Demo mode is enabled with VITE_DEMO_MODE=true.',
    });
    return demoCall();
  }

  try {
    const result = await backendCall();
    setDataMode({ usingDemoData: false, explicitDemoMode: false, reason: null });
    return result;
  } catch (error) {
    setDataMode({
      usingDemoData: true,
      explicitDemoMode: false,
      reason: localMutation
        ? `${describeFallback(error)} Changes are local/demo only.`
        : describeFallback(error),
    });
    return demoCall();
  }
}

async function withExplicitDemoMode<T>(
  backendCall: () => Promise<T>,
  demoCall: () => Promise<T>,
): Promise<T> {
  if (DEMO_MODE) {
    setDataMode({
      usingDemoData: true,
      explicitDemoMode: true,
      reason: 'Demo mode is enabled with VITE_DEMO_MODE=true.',
    });
    return demoCall();
  }

  const result = await backendCall();
  setDataMode({ usingDemoData: false, explicitDemoMode: false, reason: null });
  return result;
}

export const apiRuntime = {
  getSnapshot: () => dataModeSnapshot,
  subscribe: (listener: () => void) => {
    dataModeListeners.add(listener);
    return () => dataModeListeners.delete(listener);
  },
  isUsingDemoData: () => dataModeSnapshot.usingDemoData,
};

class ApiError extends Error {
  status: number;

  constructor(endpoint: string, status: number, message: string, method = 'GET') {
    super(`${method} ${endpoint} failed with ${status}: ${message}`);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const isFormData = typeof FormData !== 'undefined' && options?.body instanceof FormData;
  const headers = new Headers(options?.headers);
  if (!isFormData && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const message = await res.text().catch(() => res.statusText);
    throw new ApiError(endpoint, res.status, message || res.statusText, options?.method);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

function toHelpLevel(value: number | null | undefined, fallback: HelpLevel = 2): HelpLevel {
  return value && value >= 1 && value <= 4 ? (value as HelpLevel) : fallback;
}

export function toUiControl(control: ApiAdaptiveControl): AdaptiveControl {
  return {
    id: control.key,
    control_key: control.key,
    label: control.label,
    description: control.description,
    risk_level: control.risk_level,
    blocked_below_level: toHelpLevel(control.blocked_below_level, 4),
    value_type: control.value_type === 'enum' ? 'select' : control.value_type === 'integer' ? 'number' : control.value_type,
    default_value: control.default_value,
    current_value: control.default_value,
    enabled: control.enabled,
  };
}

function uniqueWarningMessages(warnings: Array<string | null | undefined>): string[] {
  const seen = new Set<string>();
  return warnings.reduce<string[]>((messages, warning) => {
    const message = warning?.trim();
    if (!message || seen.has(message)) {
      return messages;
    }
    seen.add(message);
    messages.push(message);
    return messages;
  }, []);
}

function normalizeQuestion(question: ApiQuestion, assignment?: Assignment, course?: Course): Question {
  const controls = (question.control_policy_json?.controls || []).map(toUiControl);
  const warnings = uniqueWarningMessages([
    ...(question.policy_warnings_json || []).map((warning) => warning.message),
    ...((question.control_policy_json?.policy_warnings || []).map((warning) => warning.message)),
  ]);
  const assignmentDefault = toHelpLevel(assignment?.default_help_level, 2);
  const effectiveLevel = toHelpLevel(question.help_level_override, assignmentDefault);

  return {
    ...question,
    course_id: assignment?.course_id,
    course_title: course?.title,
    assignment_title: assignment?.title,
    detected_type: question.detected_question_type || 'unknown',
    skills: question.detected_skills_json || [],
    override_help_level: question.help_level_override || undefined,
    assignment_default_level: assignmentDefault,
    effective_help_level: effectiveLevel,
    controls,
    warnings,
  };
}

async function getAssignmentMap(): Promise<Map<string, Assignment>> {
  const assignments = await request<Assignment[]>('/assignments');
  return new Map(assignments.map((assignment) => [assignment.id, assignment]));
}

export const apiClient = {
  health: () => withDemoFallback(
    () => request<{ status: string }>('/health'),
    async () => ({ status: 'ok' }),
  ),

  getCourses: () => withDemoFallback(() => request<Course[]>('/courses'), demoApi.getCourses),

  createCourse: (payload: CourseCreateRequest) =>
    withDemoFallback(
      () => request<Course>('/courses', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
      () => demoApi.createCourse(payload),
      true,
    ),

  getCourse: (id: string) => withDemoFallback(() => request<Course>(`/courses/${id}`), () => demoApi.getCourse(id)),

  getAssignments: (courseId?: string) =>
    withDemoFallback(
      () => request<Assignment[]>(courseId ? `/courses/${courseId}/assignments` : '/assignments'),
      () => demoApi.getAssignments(courseId),
    ),

  createAssignment: (payload: AssignmentCreateRequest) =>
    withDemoFallback(
      () => request<Assignment>('/assignments', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
      () => demoApi.createAssignment(payload),
      true,
    ),

  getAssignment: (id: string) => withDemoFallback(() => request<Assignment>(`/assignments/${id}`), () => demoApi.getAssignment(id)),

  updateAssignment: (id: string, payload: AssignmentUpdateRequest) =>
    withDemoFallback(
      () => request<Assignment>(`/assignments/${id}`, {
        method: 'PUT',
        body: JSON.stringify(payload),
      }),
      () => demoApi.updateAssignment(id, payload),
      true,
    ),

  getQuestions: async (assignmentId: string) => {
    if (apiRuntime.isUsingDemoData()) {
      return demoApi.getQuestions(assignmentId);
    }
    return withDemoFallback(
      async () => {
        const [assignment, questions] = await Promise.all([
          apiClient.getAssignment(assignmentId),
          request<ApiQuestion[]>(`/assignments/${assignmentId}/questions`),
        ]);
        return questions.map((question) => normalizeQuestion(question, assignment));
      },
      () => demoApi.getQuestions(assignmentId),
    );
  },

  getQuestion: async (id: string) => {
    if (apiRuntime.isUsingDemoData()) {
      return demoApi.getQuestion(id);
    }
    return withDemoFallback(
      async () => {
        const question = await request<ApiQuestion>(`/questions/${id}`);
        const assignment = await apiClient.getAssignment(question.assignment_id).catch(() => undefined);
        const course = assignment ? await apiClient.getCourse(assignment.course_id).catch(() => undefined) : undefined;
        return normalizeQuestion(question, assignment, course);
      },
      () => demoApi.getQuestion(id),
    );
  },

  createQuestion: (payload: QuestionCreateRequest) =>
    withDemoFallback(
      () => request<Question>('/questions', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
      () => demoApi.createQuestion(payload),
      true,
    ),

  deleteQuestion: (id: string) =>
    withDemoFallback(
      () => request<void>(`/questions/${id}`, {
        method: 'DELETE',
      }),
      () => demoApi.deleteQuestion(id),
      true,
    ),

  saveQuestionPolicy: (id: string, question: QuestionPolicyUpdate) =>
    withDemoFallback(
      () => request<Question>(`/questions/${id}`, {
        method: 'PUT',
        body: JSON.stringify({
          title: question.title,
          body: question.body,
          help_level_override: question.help_level_override,
          control_policy_json: question.control_policy_json,
          policy_warnings_json: question.policy_warnings_json,
          professor_notes: question.professor_notes,
          detected_question_type: question.detected_question_type,
          detected_question_type_confidence: question.detected_question_type_confidence,
          detected_skills_json: question.detected_skills_json,
          likely_course_topics_json: question.likely_course_topics_json,
        }),
      }),
      () => demoApi.saveQuestionPolicy(id, question),
      true,
    ),

  generateQuestionControls: (id: string, payload?: { title?: string; body?: string }) =>
    withDemoFallback(
      () => request<ControlGenerationResult>(`/questions/${id}/generate-controls?persist=false`, {
        method: 'POST',
        body: JSON.stringify(payload || {}),
      }),
      () => demoApi.generateQuestionControls(),
      true,
    ),

  testAsStudent: (id: string, req: TestAsStudentRequest) =>
    withExplicitDemoMode(
      () => request<TestAsStudentResponse>(`/questions/${id}/test-as-student`, {
        method: 'POST',
        body: JSON.stringify({ conversation_history: [], ...req }),
      }),
      () => demoApi.testAsStudent(id, req),
    ),

  getMaterials: () => withDemoFallback(() => request<Material[]>('/materials'), demoApi.getMaterials),

  createMaterial: (payload: MaterialCreateRequest) =>
    withDemoFallback(
      () => request<Material>('/materials', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
      () => demoApi.createMaterial(payload),
      true,
    ),

  uploadMaterial: (courseId: string, formData: FormData) =>
    withDemoFallback(
      () => request<Material>(`/courses/${courseId}/materials/upload`, {
        method: 'POST',
        body: formData,
      }),
      () => demoApi.uploadMaterial(courseId, formData),
      true,
    ),

  enableRetrieval: (materialId: string) =>
    withDemoFallback(
      () => request<Material>(`/materials/${materialId}/enable-retrieval`, { method: 'POST' }),
      () => demoApi.enableRetrieval(materialId),
      true,
    ),

  disableRetrieval: (materialId: string) =>
    withDemoFallback(
      () => request<Material>(`/materials/${materialId}/disable-retrieval`, { method: 'POST' }),
      () => demoApi.disableRetrieval(materialId),
      true,
    ),

  syncToOpenAI: (materialId: string) =>
    withDemoFallback(
      () => request<Material>(`/materials/${materialId}/sync-to-openai`, { method: 'POST' }),
      () => demoApi.syncToOpenAI(materialId),
      true,
    ),

  getRetrievalStatus: (materialId: string) =>
    withDemoFallback(
      () => request<Material>(`/materials/${materialId}/retrieval-status`),
      () => demoApi.getRetrievalStatus(materialId),
    ),

  previewFileSearch: (questionId: string, req: FileSearchPreviewRequest) =>
    withDemoFallback(
      () => request<FileSearchPreviewResponse>(`/questions/${questionId}/file-search-preview`, {
        method: 'POST',
        body: JSON.stringify(req),
      }),
      () => demoApi.previewFileSearch(questionId, req),
    ),

  getInteractions: (limit?: number) =>
    withDemoFallback(
      () => request<TutorInteraction[]>(limit ? `/interactions?limit=${limit}` : '/interactions'),
      () => demoApi.getInteractions(limit),
    ),

  getAnalytics: () => withDemoFallback(() => request<AnalyticsSummary>('/analytics/summary'), demoApi.getAnalytics),

  getCourseAnalytics: (courseId: string) => 
    withDemoFallback(() => request<AnalyticsSummary>(`/courses/${courseId}/analytics/summary`), demoApi.getAnalytics),

  getAssignmentAnalytics: (assignmentId: string) => 
    withDemoFallback(() => request<AnalyticsSummary>(`/assignments/${assignmentId}/analytics/summary`), demoApi.getAnalytics),

  getQuestionAnalytics: (questionId: string) => 
    withDemoFallback(() => request<AnalyticsSummary>(`/questions/${questionId}/analytics/summary`), demoApi.getAnalytics),

  getModelConfig: () => withDemoFallback(() => request<ModelConfig>('/model-config'), demoApi.getModelConfig),

  updateModelConfig: (payload: ModelConfig) =>
    withDemoFallback(
      () => request<ModelConfig>('/model-config', {
        method: 'PUT',
        body: JSON.stringify({
          tutor_response_provider: payload.tutor_response_provider,
          tutor_response_model: payload.tutor_response_model,
          control_generator_provider: payload.control_generator_provider,
          control_generator_model: payload.control_generator_model,
          reasoning_policy: payload.reasoning_policy,
        }),
      }),
      () => demoApi.updateModelConfig(payload),
      true,
    ),

  getDashboardData: async () => {
    const [courses, assignments, interactions, analytics] = await Promise.all([
      apiClient.getCourses(),
      apiClient.getAssignments(),
      apiClient.getInteractions(),
      apiClient.getAnalytics(),
    ]);
    const questionCount = courses.reduce((total, course) => total + course.question_count, 0);

    return {
      courses,
      assignments,
      interactions,
      analytics,
      assignmentCount: assignments.length,
      questionCount,
    };
  },

  getQuestionsByAssignmentWithCourseContext: async (assignmentId: string) => {
    if (apiRuntime.isUsingDemoData()) {
      return demoApi.getQuestions(assignmentId);
    }
    return withDemoFallback(
      async () => {
        const [questions, assignmentMap] = await Promise.all([
          request<ApiQuestion[]>(`/assignments/${assignmentId}/questions`),
          getAssignmentMap(),
        ]);
        return questions.map((question) => normalizeQuestion(question, assignmentMap.get(question.assignment_id)));
      },
      () => demoApi.getQuestions(assignmentId),
    );
  },
};
