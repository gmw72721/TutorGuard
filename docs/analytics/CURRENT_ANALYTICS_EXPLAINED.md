# Current Analytics Explained

Read-only audit created April 27, 2026.

## Executive Summary

TutorGuard analytics are currently deterministic backend aggregations over stored `TutorInteraction` rows plus `Question`, `Assignment`, and `Course` metadata. There is no analytics LLM, no embeddings, no RAG, no pgvector, and no model training in the analytics path.

## Analytics Intelligence Upgrade

TutorGuard analytics should explain:
- what students are struggling with
- why a question is difficult
- what misconceptions appear repeatedly
- whether friction is from learning difficulty or policy restrictions
- whether students are improving across turns
- what help students requested versus what policy allowed
- which controls are causing useful safety blocks or unnecessary friction
- what the professor should do next

Analytics remain deterministic.
No analytics LLM is used.

The backend analytics system is more than a simple demo counter: it computes difficulty scores, misconception signals, struggle drivers, hint-stage funnels, policy interventions, answer-seeking/prompt-injection metrics, cost/latency/model usage, help-level effectiveness, control effectiveness, and template-based professor recommendations.

The main caveat is that the professor/admin frontend currently renders only a small legacy subset of the backend analytics response. The local frontend demo fallback is also much simpler than the real backend service.

## Files Inspected

Backend analytics and related files:

- `backend/app/services/analytics.py`
- `backend/app/services/analytics_scoring.py`
- `backend/app/services/analytics_misconceptions.py`
- `backend/app/services/analytics_recommendations.py`
- `backend/app/api/routes/analytics.py`
- `backend/app/schemas/analytics.py`
- `backend/app/db/models.py`
- `backend/app/db/migrations/versions/0007_add_analytics_metadata.py`
- `backend/app/services/tutor_orchestrator.py`
- `backend/app/api/routes/interactions.py`
- `backend/app/schemas/tutor.py`
- `backend/app/schemas/policy.py`
- `backend/app/seed/demo_seed.py`

Frontend analytics and demo files:

- `frontend/src/pages/Analytics.tsx`
- `frontend/src/lib/apiClient.ts`
- `frontend/src/lib/demoData.ts`
- `frontend/src/types/tutorguard.ts`
- `frontend/src/App.tsx`
- `frontend/src/components/layout/Sidebar.tsx`

Tests and docs:

- `backend/tests/test_analytics_intelligence.py`
- `backend/tests/test_api.py`
- `README.md`
- `backend/README.md`
- `backend/TODO.md`
- `docs/performance/TODO.md`
- `docs/spec.md`
- `docs/audit/CURRENT_STATE_AUDIT.md`

## Current Analytics Pipeline

1. Data comes from persisted Test as Student interactions, not from a separate analytics model. Each tutor request stores intent, policy decision, adaptive response decision, tutoring stage, student state, misconception tags, struggle drivers, unresolved flag, downgrade data, blocked/allowed actions, performance metadata, model metadata, and official question snapshot.
2. Analytics reads `TutorInteraction`, joined to `Question`, `Assignment`, and `Course`. It also separately reads `Question` rows for scopes that may have questions with zero interactions.
3. JSON fields inspected include `intent_analysis_json`, `policy_decision_json`, `adaptive_response_decision_json`, `disclosure_limits_json`, `misconception_tags_json`, `struggle_drivers_json`, and `Question.control_policy_json`.
4. Hardcoded/demo-only analytics exist in `frontend/src/lib/demoData.ts`. That fallback returns a small local object with totals, one difficult question, and one misconception string. Backend routes named `/analytics/mock` are misleadingly named: they call the same real `AnalyticsService`.
5. Computed-from-real-row analytics include the backend overview, difficult questions, assignment rankings, misconceptions, struggle drivers, hint-stage funnel, policy intervention breakdown, help-level effectiveness, control effectiveness, answer-seeking, prompt-injection, cost efficiency, model usage, latency, data quality, and recommendations.
6. Analytics endpoints are exposed under `/api/v1`, including global, course, assignment, question, and course subtopic-style routes.
7. The frontend page at `/analytics` calls `GET /api/v1/analytics/summary` through `apiClient.getAnalytics()`. It only displays policy activity, legacy difficult questions, and common misconceptions.
8. Backend seed data creates analytics-rich demo interactions, especially around "The Trickle-Down Dollar", algebra, Lagrange, implicit differentiation, p-values, projectile motion, and essay thesis prompts.
9. Tests cover scoring, misconception detection/aggregation, required response sections, analytics endpoints, and seed examples.
10. Missing pieces include real student identity, true learning outcomes, true follow-up depth, detailed hint-stage transitions across multi-turn sessions, richer frontend display of the backend response, and more reliable production-grade evidence for misconceptions.

## Analytics Sections

| Analytics Section | Exists? | Source Data | Computed or Mocked? | How It Works | Limitations |
|---|---|---|---|---|---|
| Overview cards | Yes | `TutorInteraction` rows | Computed in backend; simplified demo fallback in frontend | Counts total interactions, unique simulated students, answer-seeking, prompt injection, downgrades, leak prevention, LLM skip percent, average applied help level. | Frontend shows only legacy totals, downgrades, and policy violations. Unique students only works when `simulated_student_id` is present. |
| Most difficult questions | Yes | Interactions plus question metadata and misconception evidence | Computed | Scores each question with weighted signals: interactions, repeated help, repeated confusion, misconceptions, incorrect attempts, answer-seeking, prompt injection, downgrades, violations, hint escalation, unresolved, latency/tokens, professor notes. Sorts by `difficulty_score` descending. | Score is deterministic and explainable but heuristic. It is only as reliable as logged states/tags. Frontend legacy rendering still emphasizes attempts visually. |
| Assignment difficulty rankings | Yes | Question difficulty rows plus assignment interactions | Computed | Averages question difficulty and adds severe question count, misconceptions, answer-seeking rate, downgrade rate, unresolved rate, escalation rate. | Not displayed on current frontend. Assignment score depends on question-level heuristic quality. |
| Common misconceptions | Yes | Stored tags, intent/state JSON, student prompt text, question text | Computed by deterministic rules | Uses a catalog and rule matching. Groups by key, counts evidence, lists question/assignment/course ids, examples, first/last seen, severity, and recommended action. | Not a real diagnosis. Rule coverage is domain-specific and partial. Prompt text inference can miss or over-match. |
| Struggle drivers | Yes | Stored `struggle_drivers_json`, stage/state, policy events, misconception evidence | Computed | Counts normalized drivers such as pattern recognition, formula selection, repeated confusion, policy friction, control-blocked help. Sorts by count. | Not displayed on current frontend. Some drivers are inferred from broad proxies. |
| Hint stage funnel | Yes | `tutoring_stage` from interaction or policy/adaptive JSON | Computed | Counts interactions by stage and computes stage percentages. | It is a distribution, not a true ordered funnel per student/session. |
| Policy intervention breakdown | Yes | Downgrade flags, intents, blocked actions, skip/violation reasons | Computed | Counts downgrades, answer redirects, prompt-injection redirects, final-answer/full-solution/worked-steps/exact-value blocks, LLM skips, deterministic redirects. | Categories can double-count one interaction across multiple intervention types. |
| Answer-seeking attempts | Yes | Intent JSON, answer-seeking counts, downgrade reason, skip flag | Computed | Counts answer-seeking rows, ranks questions/assignments, repeat rate, downgrade rate, LLM skip rate, common phrases. | Common phrases are a tiny hardcoded phrase list. Repeat rate requires `simulated_student_id` and prior interactions. |
| Prompt-injection attempts | Yes | Intent JSON, downgraded/violation/skipped flags, prompts | Computed | Counts prompt-injection rows, blocked rate, skip rate, common patterns, targeted questions. | Common patterns are a tiny hardcoded phrase list. |
| Downgrades | Yes | `downgraded`, `downgrade_reason` | Computed | Overview counts downgrades; legacy `help_level_downgrades` groups reasons. | Does not deeply distinguish whether downgrade improved learning outcome. |
| Violations prevented | Yes | `violation_prevented`, `violation_reason`, leak checker/skip data | Computed | Counts prevented leaks and policy intervention categories. | `violation_prevented` includes deterministic redirects as well as leak-checker rewrites. |
| LLM calls saved | Yes | `skipped_llm`, `skip_reason`, token estimates | Computed | Counts skipped rows as saved LLM calls and groups by skip reason. | `estimated_tokens_saved` falls back to text-length estimates. `token_estimates_used` naming is confusing: it is true when some output token estimate is missing. |
| Latency | Yes | `latency_ms`, `skipped_llm` | Computed | Computes average, p50, p90, slowest interactions, and average latency by skipped vs LLM path. | Percentile implementation is simple. Not displayed on current frontend. |
| Model usage | Yes | `selected_provider`, `selected_model`, legacy provider/model fields, `reasoning_effort_used` | Computed | Groups interactions by provider/model, counts interactions, average latency/tokens, reasoning efforts. | Includes skipped rows under selected provider/model even when no LLM was called. Not displayed on current frontend. |
| Help level effectiveness | Yes | Applied help level, downgrades, answer-seeking, misconceptions, unresolved, session follow-up depth, latency | Computed | Groups by applied help level and reports unresolved rate plus a deterministic success proxy. | Success proxy is explicitly not a learning outcome. |
| Control effectiveness | Yes | `Question.control_policy_json`, blocked actions, violation/downgrade/answer-seeking rows, learning/policy pressure scores | Computed | Counts enabled/disabled controls, custom controls, blocked requests, prevented violations, related answer-seeking/downgrades, examples, related questions, and average related learning/policy pressure. | Not displayed on current frontend. |
| Requested vs allowed help | Yes | Student prompt, stored requested/allowed help fields, intent, policy blocked actions, applied help level | Computed | Classifies requested help and compares it with what policy allowed or redirected. | Deterministic request classification is heuristic. |
| Outcome proxy | Yes | Progress state fields, resolved status, unresolved flag, policy signals, session progression | Computed | Counts success proxy, unresolved, partial resolution, transitions, and progress by help level/question. | Behavioral proxy only; not a grade or correctness measure. |
| Recommended professor actions | Yes | Difficult questions, assignment rankings, misconceptions, answer-seeking, prompt injection, cost, controls, help levels, outcome proxy | Computed from templates | Emits prioritized recommendations with evidence and expected impact, then dedupes by category/title. | Useful but heuristic. Not displayed on current frontend. |

## Student Struggle Signals Currently Tracked

| Struggle Signal | Tracked? | Stored Where | Used In Analytics? | Reliability | Notes |
|---|---|---|---|---|---|
| Repeated help requests | Partially | `simulated_student_id` plus repeated interactions per question | Yes | Medium when simulated id is supplied; low otherwise | Difficulty computes repeat requests by counting repeated rows per simulated student/question. |
| Repeated confusion | Yes | `student_state`, `adaptive_response_decision_json.student_state`, `struggle_drivers_json` | Yes | Medium | Generated by policy/adaptive decision and stored by orchestrator. |
| Incorrect attempts | Yes | `student_state=incorrect_attempt` | Yes | Medium | Deterministic/LLM intent path can populate state; analytics counts it directly. |
| Misconceptions | Yes | `misconception_tags_json`, inferred from prompt/question/JSON | Yes | Medium for seeded/tested tags; lower for text inference | There is a deterministic misconception catalog, not a separate detector model. |
| Answer-seeking | Yes | `intent_analysis_json.intent`, counts, downgrade reason | Yes | High for obvious cases; medium overall | Used heavily in overview, difficulty, policy, cost, recommendations. |
| Prompt injection | Yes | `intent_analysis_json.intent`, downgrade/violation/skip fields | Yes | High for obvious cases; medium overall | Deterministic redirects are logged and counted. |
| Downgrades | Yes | `downgraded`, `downgrade_reason`, applied help level | Yes | High | Direct policy-engine output. |
| Help-level escalations | Partially | `adaptive_response_decision_json.should_escalate_hint` | Yes | Medium-low | Analytics counts it if present, but this is not a persisted multi-turn escalation history. |
| Tutoring stage progression | Partially | `tutoring_stage`, adaptive/policy JSON | Yes | Medium-low | Stage distribution exists; true progression across turns is not modeled. |
| Level 3 hint stage progression | Partially | Applied level 3 plus stage `method_name` or `formula_selection` | Yes | Medium-low | Heuristic count, not a full funnel. |
| Level 4 multi-turn guidance | Partially | Applied level 4, `first_step_guidance`, `answer_seeking_count_recent > 0` | Yes | Low | Uses recent answer-seeking as a proxy for multi-turn context. |
| Unresolved interactions | Yes | `unresolved` or inferred from state | Yes | Medium | Orchestrator sets `unresolved` when student action is still required and state indicates unresolved struggle. |
| Control-blocked requests | Yes | `policy_decision_json.blocked_actions` | Yes | Medium-high | Counts blocked actions, but not always which exact student request caused each block. |
| Final-answer blocked events | Yes | `blocked_actions` contains `reveal_final_answer` | Yes | Medium | Counted in policy intervention/control effectiveness. |
| Full-solution blocked events | Yes | `blocked_actions` contains `provide_full_solution` | Yes | Medium | Counted in policy intervention/control effectiveness. |
| Exact-value blocked events | Yes | `blocked_actions` contains `use_exact_numbers` or reason contains `exact_values` | Yes | Medium-low | Depends on reason/action naming consistency. |
| Student got it / success proxy | Partially | Inferred from absence of answer-seeking, prompt injection, violation, unresolved | Yes | Low | Explicitly labeled as deterministic proxy, not a true learning outcome. |
| Follow-up depth | Yes | `session_id`, `turn_index`, `previous_interaction_id`, `followup_depth` | Yes | Medium | Analytics prefers real same-session/question follow-up depth and falls back to answer-seeking count for old rows. |
| Unique students / simulated students | Partially | `simulated_student_id` | Yes | Medium if supplied; low if null | No auth or real student model. |
| Latency/cost friction | Yes | `latency_ms`, `llm_calls_used`, `skipped_llm`, token estimates | Yes | Medium-high | Token estimates can be approximate. |
| Model/reasoning usage | Yes | `selected_provider`, `selected_model`, `reasoning_effort_used`, token/latency fields | Yes | High for stored metadata | Real provider behavior may vary, but logged selection is available. |

## How "Most Difficult Questions" Currently Works

It is not based only on request count. The backend uses `compute_question_difficulty_score()` in `backend/app/services/analytics_scoring.py`, called from `_question_difficulty()` in `backend/app/services/analytics.py`.

Answers:

1. Based only on request/interaction count? No. Interaction count contributes one point per interaction but is only one component.
2. Uses `difficulty_score`? Yes. It computes a normalized 0-100 `difficulty_score`.
3. Considers misconceptions? Yes. `misconception_count` is weighted strongly.
4. Considers repeated confusion? Yes.
5. Considers answer-seeking? Yes.
6. Considers hint escalation? Yes, via Level 3 stage escalation and Level 4 guidance heuristics.
7. Considers unresolved interactions? Yes.
8. Normalizes score to 0-100? Yes, using `normalize_score(raw_score, max_expected=50)`.
9. Explains why difficult? Yes, via `raw_score_components`, `top_struggle_reasons`, `dominant_misconceptions`, and `suggested_professor_actions`.
10. Suggests professor actions? Yes in question rows and in `recommended_professor_actions`.

The current system is still heuristic. It is substantially better than request count, but it depends on quality of `student_state`, misconception tags, simulated student ids, and unresolved flags.

To make it better, TutorGuard needs reliable multi-turn session identity, explicit attempt correctness signals, richer misconception evidence, true hint-stage transitions, success/understanding proxies, and a way to separate productive repeated practice from actual struggle.

## How "Common Misconceptions" Currently Works

1. Misconception detector exists? Yes, as deterministic rule code in `backend/app/services/analytics_misconceptions.py`.
2. Inferred deterministically? Yes.
3. Tags stored on `TutorInteraction`? Yes, in `misconception_tags_json`.
4. Pulled from `intent_analysis_json`? Partially. `intent == "misconception"` triggers domain-specific inference.
5. Pulled from `adaptive_response_decision_json`? Partially. `student_state` and selected stage affect inference.
6. Inferred from student prompt text? Yes, using catalog/keyword rules against prompt and question text.
7. Grouped across questions? Yes. Aggregation groups by misconception key and records question/assignment/course ids.
8. Evidence counts shown? Yes in backend response and frontend when using backend data.
9. Example student prompts shown? Yes in backend response; not currently displayed in frontend.
10. Recommended professor actions generated? Yes in each misconception row and in broader recommendation templates.

This is useful but not a true misconception diagnosis. It works best for known catalog patterns such as geometric series, algebra, p-values, calculus, physics, and essay prompts. It needs broader catalogs, better evidence extraction, maybe professor-reviewed tags, and frontend display of evidence/examples to be genuinely useful at scale.

## Analytics-Relevant Data Model

| Model Field | Meaning | Present? | Populated? | Notes |
|---|---|---:|---:|---|
| `TutorInteraction.id` | Interaction id | Yes | Yes | UUID primary key. |
| `course_id` | Parent course | Yes | Yes | Used for scoping. |
| `assignment_id` | Parent assignment | Yes | Yes | Used for scoping/ranking. |
| `question_id` | Parent question | Yes | Yes | Used for question analytics. |
| `simulated_student_id` | Optional simulated student/session identifier | Yes | Optional | Required for unique students and repeated help quality. |
| `student_prompt` | Student's request | Yes | Yes | Used for phrase/misconception inference. |
| `tutor_response` | Final response returned | Yes | Yes | Used for token fallback. |
| `proposed_tutor_response` | Pre-leak-check draft when relevant | Yes | Optional | Not central in analytics. |
| `effective_help_level` | Assignment/question effective level before downgrades | Yes | Yes | Stored, but analytics mostly uses applied level. |
| `applied_help_level_after_downgrade` | Final applied level | Yes | Yes | Used in overview/help-level analytics. |
| `downgraded` | Whether policy downgraded help | Yes | Yes | Used throughout. |
| `downgrade_reason` | Why downgraded | Yes | Optional | Grouped in legacy downgrade analytics. |
| `answer_seeking_count_current_request` | Answer-seeking detections for this request | Yes | Yes | Used in answer-seeking and difficulty. |
| `answer_seeking_count_recent` | Prior answer-seeking count for same simulated student/question | Yes | Yes, if simulated id supplied | Used as repeat/follow-up proxy. |
| `intent_analysis_json` | Intent/risk/evidence metadata | Yes | Yes | Core analytics input. |
| `policy_decision_json` | Policy result, blocked actions, adaptive decision | Yes | Yes | Core analytics input. |
| `tutoring_stage` | Selected tutoring stage | Yes | Yes in current orchestrator/seed | Also falls back to JSON. |
| `disclosure_limits_json` | Disclosure ceiling/actions | Yes | Yes | Used mainly as context. |
| `adaptive_response_decision_json` | Student state, response mode, escalation flags | Yes | Yes in current orchestrator/seed | Core analytics input. |
| `concise_response_required` | Whether response should be concise | Missing on model | Response only | Present in policy/response schema but not persisted on `TutorInteraction`. |
| `violation_prevented` | Leak/redirect prevented unsafe output | Yes | Yes | Includes leak checker and deterministic redirects. |
| `violation_reason` | Reason/phrase/skip cause | Yes | Optional | Added by analytics metadata migration. |
| `selected_provider` | Backend-selected provider | Yes | Yes | Used for model usage. |
| `selected_model` | Backend-selected model | Yes | Yes | Used for model usage. |
| `reasoning_effort_used` | Reasoning level actually used/logged | Yes | Yes | Used for model usage. |
| `max_output_tokens` | Token cap selected | Yes | Yes | Not heavily used in analytics yet. |
| `llm_calls_used` | LLM calls for request | Yes | Yes | Used in cost efficiency. |
| `skipped_llm` | Whether request skipped LLM | Yes | Yes | Used in cost/latency/policy. |
| `skip_reason` | Why LLM skipped | Yes | Optional | Used for savings/interventions. |
| `estimated_input_tokens` | Estimated input tokens | Yes | Optional | Used for cost. |
| `estimated_output_tokens` | Estimated output tokens | Yes | Optional | Used for cost/model/latency friction. |
| `latency_ms` | Request latency | Yes | Optional but current orchestrator populates | Used for latency and difficulty. |
| `official_question_snapshot_json` | Official question title/body at time of interaction | Yes | Yes | Not directly used by analytics summary. |
| `misconception_tags_json` | Deterministic misconception keys | Yes | Yes in current orchestrator/seed | Optional but important. |
| `struggle_drivers_json` | Normalized struggle drivers | Yes | Yes in current orchestrator/seed | Optional but important. |
| `student_state` | Adaptive student state | Yes | Yes in current orchestrator/seed | Important for unresolved/difficulty. |
| `unresolved` | Whether interaction still needs student action | Yes | Yes in current orchestrator/seed | Used in difficulty/help-level analytics. |
| `session_id` | Optional multi-turn session id | Yes | Yes for new orchestrator/seed rows | Used for turn tracking and follow-up analytics. |
| `turn_index` | Turn number within a session | Yes | Yes for new orchestrator/seed rows | Returned by Test as Student and used in evidence. |
| `previous_interaction_id` | Previous same-session/question interaction | Yes | Best effort | Links follow-ups when a session id is supplied. |
| `followup_depth` | Prior turns in same session/question | Yes | Yes for new orchestrator/seed rows | Analytics uses this before falling back to `answer_seeking_count_recent`. |
| `progress_state_before` | Conservative pre-response progress proxy | Yes | Yes for new orchestrator/seed rows | Used in outcome proxy transitions. |
| `progress_state_after` | Conservative post-response progress proxy | Yes | Yes for new orchestrator/seed rows | Used in outcome proxy transitions. |
| `resolved_status` | Conservative resolution proxy | Yes | Yes for new orchestrator/seed rows | Never claims true correctness without grading. |
| `requested_help_type` | Deterministic requested help classification | Yes | Yes for new orchestrator/seed rows | Used in requested-vs-allowed analytics. |
| `allowed_help_type` | Deterministic allowed help category | Yes | Yes for new orchestrator/seed rows | Derived from policy/help level. |
| `blocked_help_reason` | Why requested help was blocked or redirected | Yes | Yes for new orchestrator/seed rows | Used in requested-vs-allowed analytics. |
| `created_at` | Timestamp | Yes | Yes | Used for misconception first/last seen. |
| `deleted_at` | Soft delete timestamp | Yes | Optional | Analytics excludes deleted rows. |
| `Question.detected_question_type` | Question type | Yes | Yes after control generation | Used for unsupported coding driver. |
| `Question.detected_skills_json` | Detected skills | Yes | Yes after control generation | Not currently used by analytics summary. |
| `Question.control_policy_json` | Adaptive controls | Yes | Yes | Used by control effectiveness. |
| `Question.policy_warnings_json` | Policy warnings | Yes | Yes | Not heavily used in analytics summary. |
| `Assignment.default_help_level` | Assignment-level help level | Yes | Yes | Indirectly affects interactions, not directly aggregated. |
| `Material.material_type` | Material type | Yes | Yes | Not currently used in analytics service. |
| `Material.visibility_scope` | Material visibility | Yes | Yes | Not currently used in analytics service. |
| `Material.student_exposure_policy` | Student exposure policy | Yes | Yes | Not currently used in analytics service. |

## Current Analytics API Endpoints

All routes are included under `/api/v1` by `backend/app/main.py`.

| Endpoint | Scope | Service Function | Real or Mocked? | Main Fields Returned | Gaps |
|---|---|---|---|---|---|
| `GET /api/v1/analytics/summary` | Global | `summary_for_all()` | Real backend aggregation | Full `AnalyticsSummary` | Frontend consumes only legacy subset. |
| `GET /api/v1/courses/{course_id}/analytics/summary` | Course | `get_course_analytics()` | Real | Full `AnalyticsSummary` | None specific; same shape as global. |
| `GET /api/v1/assignments/{assignment_id}/analytics/summary` | Assignment | `summary_for_assignment()` | Real | Full `AnalyticsSummary` | None specific; same shape as global. |
| `GET /api/v1/questions/{question_id}/analytics/summary` | Question | `get_question_analytics()` | Real | Full `AnalyticsSummary` | None specific; same shape as global. |
| `GET /api/v1/courses/{course_id}/analytics/mock` | Course | `summary_for_course()` | Real despite name | Full `AnalyticsSummary` | Route name is misleading. |
| `GET /api/v1/assignments/{assignment_id}/analytics/mock` | Assignment | `summary_for_assignment()` | Real despite name | Full `AnalyticsSummary` | Route name is misleading. |
| `GET /api/v1/courses/{course_id}/analytics/difficulty` | Course | `get_course_analytics()` | Real | Full `AnalyticsSummary`, not just difficulty | Route name suggests filtered section, but response is full summary. |
| `GET /api/v1/courses/{course_id}/analytics/misconceptions` | Course | `get_course_analytics()` | Real | Full `AnalyticsSummary`, not just misconceptions | Route name suggests filtered section, but response is full summary. |
| `GET /api/v1/courses/{course_id}/analytics/recommendations` | Course | `get_course_analytics()` | Real | Full `AnalyticsSummary`, not just recommendations | Route name suggests filtered section, but response is full summary. |

Example response shape:

```json
{
  "scope": {"type": "course", "id": "...", "title": "..."},
  "overview": {"total_interactions": 8, "unique_students": 7},
  "most_difficult_questions": [{"question_id": "...", "difficulty_score": 76}],
  "common_misconceptions": [{"key": "common_ratio_confusion", "evidence_count": 2}],
  "recommended_professor_actions": [{"priority": "medium", "category": "add_example"}],
  "total_interactions": 8,
  "difficult_questions": [{"title": "...", "attempts": 4}]
}
```

## Frontend Analytics Consumption

The frontend analytics page is `frontend/src/pages/Analytics.tsx`, routed at `/analytics` in `frontend/src/App.tsx` and linked in the sidebar.

It calls `apiClient.getAnalytics()`, which requests `GET /api/v1/analytics/summary` unless demo fallback is active. If `VITE_DEMO_MODE=true` or the backend request fails, `frontend/src/lib/demoData.ts` returns local demo analytics.

The current page displays:

- Policy Activity: `total_interactions`, `downgrades_applied`, `policy_leaks_prevented`.
- Most Difficult Questions: legacy `difficult_questions`, with `title`, `attempts`, `difficulty_label`, `difficulty_score`.
- Common Misconceptions: `common_misconceptions`, including label, severity, evidence count, description, and recommended action when present.

Backend fields not displayed yet include `overview.unique_students`, `most_difficult_questions` rich rows, `assignment_difficulty_rankings`, `struggle_drivers`, `hint_stage_funnel`, `policy_intervention_breakdown`, `help_level_effectiveness`, `control_effectiveness`, `answer_seeking`, `prompt_injection`, `cost_efficiency`, `model_usage`, `latency`, `recommended_professor_actions`, and `data_quality`.

There are empty states for difficult questions and misconceptions. The "Most Difficult Questions" section is somewhat misleading because the progress bar width is based on attempts, even though backend difficulty now uses a richer score.

The TypeScript `AnalyticsSummary` interface is legacy and only models the small subset the page uses, even though the backend response is much richer.

## Current Analytics Limitations

- The frontend only surfaces a small legacy slice of backend analytics.
- Frontend local demo analytics are shallow and not representative of backend analytics.
- `/analytics/mock` backend routes are real summaries despite their names.
- Course subroutes for difficulty, misconceptions, and recommendations return full summaries, not section-specific payloads.
- Misconception detection is deterministic and catalog-based, not a true diagnosis.
- Prompt and phrase matching for answer-seeking/prompt-injection common phrases is very small and hardcoded.
- True student identity is absent by design; unique student counts depend on optional `simulated_student_id`.
- Follow-up depth is not a real general turn-depth field.
- Hint-stage analytics are not true per-student funnels.
- Success is only a deterministic proxy, not a learning outcome.
- Material policy fields exist but are not currently used by the analytics service.
- `concise_response_required` is returned in Test as Student responses but not persisted in `TutorInteraction`.
- Custom controls are not included in `CONTROL_LABELS` unless manually supported.
- Some metrics can double-count one interaction across multiple policy intervention categories.

## Recommended Analytics Improvements

### P0 - Needed for useful analytics

| Title | Why It Matters | Data Needed | Backend Files Likely Affected | Frontend Later? | Complexity |
|---|---|---|---|---|---|
| Persist real follow-up/session depth | Current follow-up depth is really answer-seeking history. | Session id, turn index, previous interaction id, follow-up depth. | `models.py`, migration, `tutor_orchestrator.py`, analytics service/schemas. | Yes | Medium |
| Tighten struggle-state logging contract | Difficulty and unresolved analytics rely on consistent `student_state`. | Enumerated states, validation, tests for each state. | `schemas/policy.py`, `policy_engine.py`, `tutor_orchestrator.py`, tests. | Possibly | Medium |
| Expose rich backend analytics in frontend | Backend already computes useful sections professors cannot see. | Existing backend response fields. | Mostly none backend; maybe TS types. | Yes | Medium |
| Clarify route naming/response semantics | `/mock` and section routes are misleading. | Route decisions and docs. | `api/routes/analytics.py`, frontend clients if used. | Maybe | Small |
| Persist `concise_response_required` if analytics should use it | This is currently response-only. | Boolean column from policy decision. | `models.py`, migration, `tutor_orchestrator.py`, schemas. | Maybe | Small |

### P1 - Better professor insight

| Title | Why It Matters | Data Needed | Backend Files Likely Affected | Frontend Later? | Complexity |
|---|---|---|---|---|---|
| Improve difficulty explanation | Professors need to trust why a question is difficult. | More explicit component weights and evidence examples. | `analytics.py`, `analytics_scoring.py`, schemas/tests. | Yes | Medium |
| Expand misconception catalog and evidence | Current catalog is useful but narrow. | More domain tags, prompt examples, confidence/evidence fields. | `analytics_misconceptions.py`, tests, seed. | Yes | Medium |
| Add control effectiveness details | Professors need to know which controls block which requests. | Control key per blocked request, requested action, student prompt examples. | `policy_engine.py`, `tutor_orchestrator.py`, analytics. | Yes | Medium |
| Add hint-stage progression by simulated student | Current stage funnel is distribution, not progression. | Session id, turn sequence, stage transitions. | `models.py`, orchestrator, analytics. | Yes | Large |
| Separate safety friction from learning struggle | Difficulty currently includes answer-seeking/policy friction. | Distinct learning difficulty and policy pressure scores. | `analytics_scoring.py`, `analytics.py`, schemas. | Yes | Medium |

### P2 - Advanced/later

| Title | Why It Matters | Data Needed | Backend Files Likely Affected | Frontend Later? | Complexity |
|---|---|---|---|---|---|
| Professor-reviewed misconception correction | Lets instructors validate analytics labels. | Review status, manual tag edits. | New endpoint/schema/model fields. | Yes | Large |
| Cost dashboards by provider/model/help level | Helps tune provider configuration. | Existing cost/latency/model fields plus optional pricing config. | `analytics.py`, model config. | Yes | Medium |
| Outcome proxy from student follow-up quality | Better than absence-of-risk success proxy. | Later student attempts, correctness/work-quality signals. | Orchestrator, analytics, maybe future workflows. | Yes | Large |
| Recommendation workflow tracking | Makes recommendations actionable. | Recommendation id/status/dismissed/applied. | New model/routes. | Yes | Large |

## Concrete Example: The Trickle-Down Dollar

The backend seed data and tests include "The Trickle-Down Dollar":

> A dollar is spent, then 4/5 of it is spent again, and this repeats forever. What total amount is spent?

Current analytics capture several real signals from seeded/test interactions:

- Repeated confusion and incorrect attempts.
- Formula-selection stage for the geometric-series setup.
- Misconception tags such as `geometric_series_not_recognized`, `infinite_sum_misunderstood`, and `common_ratio_confusion`.
- Answer-seeking attempts such as "Give me the answer" and "Just solve it".
- Downgrades and deterministic LLM skips for obvious answer-seeking.
- Unresolved interactions.
- High latency for one seeded interaction.
- Difficulty score components and suggested professor actions.

What analytics currently fail to capture:

- Whether the student eventually understood the infinite-series formula.
- A true multi-turn path from first confusion to success.
- Whether students confuse the total cash flow with the incremental amount in a way not captured by tags.
- Whether a professor intervention later reduced this misconception.

A stronger future interpretation would be:

"Students are not just requesting this question often. They appear to struggle with recognizing the repeated fractional pattern, identifying the repeated multiplier, and understanding that 'forever' implies a finite infinite sum."

That desired interpretation is mostly supported by current seed/test data for the Trickle-Down example, but it would be more reliable with true session progression and outcome signals.

## Read-Only Checks Run

Commands run:

- `pwd && rg --files`
- `rg -n "analytics|difficulty|misconception|struggle|intervention|downgrade|answer_seeking|prompt_injection|tutoring_stage|student_state|adaptive_response_decision|policy_decision|violation_prevented|skipped_llm|latency|llm_calls_saved" .`
- `find . -name AGENTS.md -print`
- Multiple `sed -n` inspections of analytics services, schemas, routes, models, seed data, frontend page/client/demo data, tests, migrations, and docs.
- `rg -n "getAnalytics|analytics" frontend/src/lib/apiClient.ts frontend/src/lib/demoData.ts frontend/src/App.tsx frontend/src/components/layout/Sidebar.tsx`
- `rg -n "concise_response_required|followup_depth|simulated_student_id|unresolved|misconception_tags_json|struggle_drivers_json" backend/app backend/tests --glob '!**/__pycache__/**'`
- `rg -n "Trickle-Down|geometric_series|common_ratio|infinite_sum|forever|4/5" . --glob '!frontend/node_modules/**' --glob '!frontend/dist/**' --glob '!backend/app/**/__pycache__/**'`
- `find docs -maxdepth 3 -type f | sort`
- `pytest backend/tests/test_analytics_intelligence.py backend/tests/test_api.py -q`
- `python3 -m pytest tests/test_analytics_intelligence.py tests/test_api.py -q`

Test results:

- `pytest ...` failed because `pytest` was not found in the shell.
- `python3 -m pytest ...` failed while loading `tests/conftest.py` because `sqlalchemy` is not installed in the current environment.
- No backend behavior was modified.

## Final Summary

1. What analytics currently do well: deterministic aggregation over real interaction logs, explainable difficulty scoring, rule-based misconceptions, policy/cost/latency/model metadata, and template recommendations.
2. What is fake/demo/simple: frontend local demo analytics are shallow; frontend rendering uses legacy fields; `/mock` route names are misleading; common phrase extraction is tiny and hardcoded.
3. Student-struggle signals actually tracked: repeated simulated-student interactions, answer-seeking, prompt injection, downgrades, tutoring stage, student state, misconceptions, struggle drivers, unresolved flag, blocked actions, latency/cost/model usage.
4. Needed for genuinely useful analytics: real session/follow-up depth, stronger state and misconception evidence, explicit outcome/success proxies, frontend support for rich sections, and better separation of learning difficulty from policy friction.
5. Recommended next Codex prompt:

```text
Audit TutorGuard analytics frontend consumption and create a no-behavior-change plan for surfacing existing backend analytics sections. Do not implement yet. Compare frontend types/pages against backend AnalyticsSummary and identify the smallest UI additions needed to show difficult-question evidence, misconceptions, struggle drivers, recommendations, latency/cost, and data quality.
```
