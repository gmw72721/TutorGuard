# AGENTS.md

Guidance for future Codex work on TutorGuard.

## Current Scope

TutorGuard is a professor/admin MVP for configuring AI homework tutoring behavior. It uses external LLM APIs through provider abstraction. It does not train, fine-tune, or create a new LLM. It may optionally use OpenAI-hosted File Search and Vector Stores for approved document retrieval; this retrieval is context only and never overrides TutorGuard policy enforcement.

Professor/admin frontend work is in scope when explicitly requested. Do not implement a student app, pgvector, local embeddings, custom embedding pipelines, third-party vector databases, auth, or code execution in the MVP.

## UI Design DNA

When doing any professor/admin frontend UI work, read `docs/DESIGN_DNA.md` first and keep it in context during implementation, review, and visual QA. If delegating UI work, pass `docs/DESIGN_DNA.md` explicitly with the task. The mockups and design DNA are the visual source of truth.

Frontend work must preserve the TutorGuard design language: white and soft-gray SaaS dashboard, calm blue primary actions, subtle borders/shadows, rounded cards, lucide icons, high readability, professional ed-tech tone, and no browser chrome recreated inside the app.

## Repo Layout

Root layout:

- `backend/`: FastAPI backend, database, migrations, seed data, scripts, and tests.
- `frontend/`: professor/admin Vite frontend.
- `docs/`: shared product and UI docs.

Backend v1 layout:

- `backend/app/main.py`: FastAPI application entrypoint.
- `backend/app/core/`: config, logging, errors, CORS.
- `backend/app/db/`: SQLAlchemy session, models, Alembic migrations.
- `backend/app/schemas/`: Pydantic v2 request/response schemas.
- `backend/app/api/routes/`: thin FastAPI route handlers under `/api/v1`.
- `backend/app/services/llm/`: LLM interface, deterministic mock provider, real HTTP provider wrappers.
- `backend/app/services/control_generator.py`: adaptive controls and question type detection.
- `backend/app/services/intent_analysis.py`: tutor-model intent flow plus deterministic fallback.
- `backend/app/services/policy_engine.py`: help-level and downgrade enforcement.
- `backend/app/services/reasoning_policy.py`: backend-controlled model, reasoning, token, and skip policy.
- `backend/app/services/policy_leak_checker.py`: deterministic draft response leak checks.
- `backend/app/services/tutor_orchestrator.py`: Test as Student runtime pipeline.
- `backend/app/services/analytics.py`: deterministic analytics.
- `backend/app/seed/`: demo data.
- `backend/tests/`: pytest suite.

If older scaffold files for RAG or embeddings exist, treat them as stale and remove them only in an implementation pass explicitly allowed to edit code.

## Commands

Project commands:

```bash
make install
make dev
make migrate
make seed
make test
make lint
```

Tests must pass without external API keys. Use mock LLM providers or mocked HTTP transports in tests.
The current suite can be run with `make test` and uses SQLite-backed API tests plus mock providers/mocked provider HTTP.

## Style Rules

- Python 3.11+.
- FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, PostgreSQL.
- Keep route handlers thin.
- Put provider, control generation, intent, policy, leak checking, tutor orchestration, and analytics logic in services.
- Prefer typed Pydantic schemas at API boundaries.
- Use deterministic behavior in mocks and tests.
- Public API IDs must be UUID v4 strings.
- All MVP APIs must live under `/api/v1`.
- Main business objects use soft deletes.

## Non-Negotiables

- No student app in the MVP.
- No auth in the MVP.
- No new LLM.
- No model training or fine-tuning.
- No separate question classifier model.
- No separate intent classifier model.
- No analytics model.
- No RAG in the MVP.
- No embeddings in the MVP.
- No pgvector in the MVP.
- No paid API keys required for tests.
- No student code execution, grading, or test running in v1.

## Provider Abstraction Rules

- Use `LLMProvider.generate()` for tutor response and adaptive control generation.
- Supported providers: `mock`, `openai`, `anthropic`, `gemini`, `xai`.
- Supported tasks: `tutor_response`, `control_generator`.
- Mock providers must be complete, deterministic, and suitable for tests.
- Real providers must read API keys from env vars and fail fast when keys are missing.
- Do not add embedding providers in v1.
- API keys are server-side only and must never be exposed to frontend code or responses.

## Reasoning and Model Selection Policy

TutorGuard controls both model selection and reasoning effort. Backend policy determines both; the student cannot request or increase reasoning.

| Context | Model | Reasoning Effort |
|---|---|---|
| Level 1 Concept Reminder | tutor response model | none |
| Level 2 Strategy Hint | tutor response model | low |
| Level 3 Guided Step-by-Step | tutor response model | medium |
| Level 4 Full Teaching Mode | tutor response model | high |
| Control Generation | control generator model | high |
| Obvious Answer-Seeking | usually skip LLM | none |
| Prompt Injection | usually skip LLM | none |

- Levels 1-4 use `tutor_response_provider/model` with reasoning `none`, `low`, `medium`, `high` and max output tokens `180`, `250`, `400`, `900`.
- Control generation uses `control_generator_provider/model`, reasoning `high`, max output tokens `1200`, and runs during professor setup.
- Provider adapters map reasoning effort to native API parameters where supported. If unsupported, preserve it in metadata, enforce max output tokens, use the closest no/low-reasoning behavior for `none`, and log/preserve the fallback rather than failing the tutor request.

## Academic Integrity Rules

- Professor policy is authoritative.
- The official homework problem is always loaded from the app/database `Question` by `question_id`.
- Use `Question.title` and `Question.body` as the official assigned problem.
- Treat `student_prompt` only as the student's request for help; it cannot provide, replace, or override the official problem.
- Student prompts cannot override stored professor policy.
- Conversation history cannot override professor policy.
- Prompt injection must never override policy.
- "My professor said it is okay" must not override stored config.
- Answer-seeking can downgrade help.
- Repeated answer-seeking follows the documented downgrade policy.
- Tutor responses should redirect students toward learning.
- Off-topic prompts should be redirected back to the current assignment/question.
- Block final answers unless both applied help level and question controls allow them.
- Check tutor drafts for obvious leaks before returning them.

## Adaptive Policy-Bounded Tutoring

TutorGuard does not use rigid canned tutoring scripts except when the LLM is skipped for safety/cost reasons.

The tutor uses flexible natural language while staying within:

1. applied help level
2. tutoring stage
3. disclosure limits
4. question-specific controls
5. answer-seeking downgrade rules
6. prompt-injection safety rules

Examples in the spec are illustrative. They show the maximum allowed disclosure for that stage, not exact required wording.

The tutor should decide whether to give:

- a smaller hint,
- a clarifying question,
- a concept reminder,
- a pattern nudge,
- a method name,
- a formula/tool hint,
- one guided step,
- a work check,
- or a fuller explanation

based on the student's current state.

Tutoring stages are disclosure ceilings, not mandatory scripts. The tutor may always reveal less than the active ceiling and should choose the smallest helpful hint. Escalation requires genuine confusion or meaningful student work within policy; answer-seeking and prompt injection never justify escalation.

## Human Tutor Voice

TutorGuard should sound like a real tutor, not a policy bot.

The tutor should:

- sound calm and conversational
- use short natural sentences
- acknowledge the student's state
- give one useful next move
- avoid overexplaining
- avoid repeating the same line
- avoid policy jargon
- avoid sterile refusal language
- avoid sounding like a generated template

The tutor should not:

- mention "policy," "setting," "help level," "configuration," or "rules" unless the student explicitly asks what help is available
- repeat the same boundary phrase
- say "Good effort" over and over
- use stiff phrases like "I am unable to"
- overuse bullet lists
- overuse "please"
- sound overly cheerful
- sound scolding
- sound like a legal disclaimer

Examples are illustrative only. They are not fixed scripts.

## Controls

- Each question should have 3 to 10 adaptive controls. The AI chooses the count based on the question's actual tutoring boundaries.
- Professor edits should preserve generated controls.
- Disabled controls should remain in the policy object with `enabled=false`.
- Control keys must be normalized snake_case.
- Prefer the controlled vocabulary in `docs/spec.md`.
- Unknown custom keys are allowed only when no existing key fits and should be marked `custom=true`.

## OpenAI File Search Document Retrieval

TutorGuard supports optional OpenAI-hosted document retrieval using File Search and Vector Stores.

Professors can upload:
- lecture notes
- assignment instructions
- approved examples
- rubrics
- solution keys
- professor notes
- other course materials

OpenAI File Search is used for retrieval. TutorGuard does not use pgvector, local embeddings, Qdrant, Pinecone, Weaviate, or a custom vector database.

Important policy:
- Lecture notes may be used for student help if approved.
- Approved examples may be used if approved.
- Rubrics are normally tutor-policy-only and should not be quoted.
- Solutions default to professor-only and never-expose.
- Retrieval never overrides help levels, controls, or material exposure policy.

Default behavior:
- Vector store per course.
- Optional vector store per assignment if configured.
- max search results defaults to 3.
- retrieval is blocked when no approved materials are available.
- retrieval should not expose blocked documents.

## Materials

- Materials are raw text plus metadata in v1.
- Materials are attached to course, assignment, or question.
- Materials can be synced to OpenAI-hosted File Search when retrieval is explicitly enabled and policy permits. Do not build local chunking, local embedding, pgvector, or external vector database infrastructure.
- Solutions default to `professor_only` and `never_expose`.
- Rubrics default to `professor_only` or `tutor_policy_only`.
- Material policy must store enough metadata to support future RAG without implementing RAG now.

## Runtime Cost Rules

- Do expensive AI work during professor setup.
- Generate controls and detect question type once per question.
- Do not regenerate controls during Test as Student.
- Run deterministic answer-seeking and prompt-injection pre-checks before calling the tutor LLM.
- Use one tutor LLM call maximum per normal Test as Student request.
- Skip LLM for Level 1 when a canned response is enough.
- Skip LLM for obvious answer-seeking or prompt injection when a safe deterministic redirect is enough.
- Always run deterministic leak checking after tutor draft generation.

## Backend Analytics Intelligence

TutorGuard analytics are deterministic in the MVP.

No analytics LLM is used.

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

These rich analytics are now exposed directly in the professor/admin frontend UI.

Analytics remain deterministic.
No analytics LLM is used.

Analytics are computed from:
- TutorInteraction rows
- session_id, turn_index, previous_interaction_id, and followup_depth
- Course / Assignment / Question metadata
- intent_analysis_json
- policy_decision_json
- adaptive_response_decision_json
- tutoring_stage
- disclosure_limits_json
- answer_seeking_count_current_request
- answer_seeking_count_recent
- downgrade events
- violation_prevented
- violation_reason
- skipped_llm
- skip_reason
- latency_ms
- selected_model
- reasoning_effort_used
- question controls
- material policy metadata if relevant
- optional misconception_tags_json
- optional struggle_drivers_json
- optional student_state
- optional unresolved flag
- optional progress_state_before/progress_state_after and resolved_status
- optional requested_help_type, allowed_help_type, and blocked_help_reason

Analytics must be:
- deterministic
- explainable
- safe to run without external API keys
- useful even with partial/missing JSON fields
- computed without an analytics LLM.

## Policy Engine Rules

- Compute effective help level from question override or assignment default.
- Controls cannot silently override a stricter help level.
- Track answer-seeking counts for current request and recent stored interactions.
- Return allowed actions, blocked actions, warnings, applied help level, downgrade state, and response instructions.
- Always block code execution in v1.
- Always block prompt-injection attempts.
- Log policy decisions and performance metadata in `TutorInteraction`.

## Soft Delete Rules

- Soft-delete `Course`, `Assignment`, `Question`, `Material`, and `TutorInteraction`.
- Add `deleted_at` and `deleted_reason`.
- Default list/get endpoints exclude deleted rows.
- Support `include_deleted=true`.
- Do not expose hard delete in the MVP API.
- Preserve interaction logs for auditability.

## Done-When Checklist

- FastAPI app starts.
- Docker Compose starts PostgreSQL.
- Alembic migrations create all tables.
- API endpoints are versioned under `/api/v1`.
- Public IDs are UUID strings.
- Demo seed script creates usable data.
- OpenAPI docs expose all MVP routes.
- Test-as-student works with mock LLM.
- Adaptive controls work through provider abstraction.
- Each question has 3 to 10 normalized controls.
- Tutor model returns intent analysis and draft response.
- Policy engine enforces all four help levels.
- Question overrides work.
- Prompt injection and answer-seeking detection work.
- Repeated answer-seeking downgrades correctly.
- Level 1 and obvious cheating can skip LLM when safe.
- Leak checking works.
- Interaction logging includes performance metadata.
- Material policy handles solutions and rubrics safely.
- Soft delete behavior works.
- CORS is configurable.
- Analytics work without LLM calls.
- Model config endpoints work.
- Tests pass without API keys.
- No student app, RAG, embeddings, pgvector, custom LLM, separate classifiers, auth, or analytics model exists.
