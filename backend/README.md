# TutorGuard

TutorGuard is a professor/admin MVP for configuring AI homework tutoring behavior. Professors create courses, assignments, questions, adaptive controls, material metadata, and policies that determine how much AI help a student can receive.

TutorGuard uses external LLM APIs through provider abstraction. It does not train or fine-tune a model.

Current status: MVP backend plus professor/admin frontend pass is active for the documented v1 scope. Project
packaging, FastAPI startup, settings, CORS, logging, PostgreSQL Docker Compose,
Alembic setup, SQLAlchemy models, Pydantic schemas, first migration, LLM provider
abstractions, model-config/provider endpoints, deterministic policy safety,
adaptive controls, intent analysis, raw material APIs, CRUD APIs, Test as
Student orchestration, interaction logging, analytics, seed data, and focused
tests exist. Real OpenAI, Anthropic, Gemini, and xAI HTTP wrappers are
implemented and read API keys from env vars. Mock remains available for the
deterministic test suite.

## What TutorGuard Is Not

- Not a new LLM.
- Not a trained, fine-tuned, or custom neural network.
- Not a student-facing app in the MVP.
- Not a RAG or embedding system in the MVP.
- Not a vector database product.
- Not a separate question classifier model.
- Not a separate intent classifier model.
- Not an analytics model.

Question type detection happens during adaptive control generation. Intent analysis happens inside the tutor response model flow. Analytics are computed deterministically from stored data.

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

The tutor should decide whether to give a smaller hint, a clarifying question, a concept reminder, a pattern nudge, a method name, a formula/tool hint, one guided step, a work check, or a fuller explanation based on the student's current state.

## MVP Scope

The MVP is usable through:

- REST APIs under `/api/v1`
- OpenAPI/Swagger docs
- Seed/demo data
- Automated tests
- A professor/admin frontend
- A backend `Test as Student` endpoint

`GET /api/v1/health` is the canonical health route. `GET /api/health` may remain available as an optional non-MVP compatibility/ops endpoint for deployment checks.

The MVP includes:

- Course, assignment, question, material, policy, model config, interaction, and analytics APIs.
- Adaptive controls generated once per question during professor setup.
- A policy engine that enforces five academic help levels.
- Deterministic answer-seeking and prompt-injection pre-checks.
- Deterministic leak checking before returning tutor output.
- Mock LLM provider support for local development and tests.
- External LLM provider wrappers for OpenAI, Anthropic, Gemini, and xAI.
- Raw text material records with nuanced visibility and exposure policy.
- Soft deletes and UUID public IDs.

The MVP does not include:

- RAG
- embeddings
- pgvector
- vector retrieval
- material chunking
- automatic retrieval of course materials into tutor prompts
- code execution, code grading, or code tests
- auth
- a student app

Future versions may add RAG and embeddings, but v1 must not require them.

## Tech Stack

- Python 3.11+
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- pytest
- httpx
- ruff
- Docker Compose with PostgreSQL only

Tests must run without external API keys.

## Planned Repository Layout

```text
app/
  main.py
  core/
    config.py
    logging.py
    errors.py
    cors.py
  db/
    session.py
    models.py
    migrations/
  schemas/
    course.py
    assignment.py
    question.py
    material.py
    tutor.py
    policy.py
    model_config.py
    analytics.py
  api/
    routes/
      health.py
      courses.py
      assignments.py
      questions.py
      materials.py
      tutor.py
      interactions.py
      analytics.py
      model_config.py
      providers.py
  services/
    llm/
      base.py
      mock.py
      openai_provider.py
      anthropic_provider.py
      gemini_provider.py
      xai_provider.py
      factory.py
    control_generator.py
    intent_analysis.py
    material_retrieval_policy.py
    openai_file_search.py
    mock_file_search.py
    policy_engine.py
    reasoning_policy.py
    policy_leak_checker.py
    tutor_orchestrator.py
    analytics.py
  seed/
    demo_seed.py

tests/
  test_policy_engine.py
  test_control_generator.py
  test_intent_analysis.py
  test_policy_leak_checker.py
  test_tutor_orchestrator.py
  test_api.py
  test_model_config.py
  test_material_policy.py
  test_soft_delete.py
```

Older scaffold files related to RAG or embeddings should be removed in the implementation pass. They are not part of the MVP architecture.

## Setup

Use Python 3.11 or newer.

```bash
cp .env.example .env
make install
make dev
make migrate
make seed
make test
make lint
```

The Makefile uses `.venv/bin/python` when a local virtual environment exists, otherwise it falls back to `python3.11`. Override it if your Python 3.11+ binary has another name:

```bash
make install PYTHON=/path/to/python3
```

Docker Compose should start PostgreSQL. Alembic should create all tables. FastAPI should expose Swagger docs at `/docs`.

For local development:

```bash
docker compose up -d
make migrate
make seed
make dev
```

## Environment Variables

Runtime development should use a real provider plus API key. Tests use mock
providers and mocked HTTP transports so they do not spend API credits.

Settings are loaded from environment variables and `.env`. Environment variables take precedence over `.env` values.

Key variables:

- `DATABASE_URL`
- `APP_ENV`
- `CORS_ALLOW_ORIGINS` as a JSON array, for example `["http://localhost:3000","http://localhost:5173"]`
- `CORS_ALLOW_CREDENTIALS`
- `LLM_PROVIDER`
- Provider API keys and default model names for OpenAI, Anthropic, Gemini, and xAI.

No embedding or RAG environment variables are part of v1.

The default runtime provider is OpenAI. Automated tests force the mock provider so they do not spend API credits.

Real provider wrappers require their matching env key:

- `OPENAI_API_KEY` for `openai`
- `ANTHROPIC_API_KEY` for `anthropic`
- `GEMINI_API_KEY` for `gemini`
- `XAI_API_KEY` for `xai`

Missing keys fail fast instead of silently falling back. To switch providers at
runtime, update `.env` before the first `ModelConfig` row is created, or use
`PUT /api/v1/model-config`.

## API Versioning

All MVP endpoints live under `/api/v1`. Future breaking changes should use `/api/v2`.

Examples:

- `GET /api/v1/health`
- `POST /api/v1/courses`
- `POST /api/v1/questions/{question_id}/test-as-student`

Unversioned endpoints should not be used except for an optional root health check.

The official homework problem for Test as Student always comes from the app/database
`Question` record loaded by `question_id`. The request body only accepts
`student_prompt`, `conversation_history`, and optional simulation metadata. The student
prompt is a request for help and can never provide, replace, or override the official
problem text.

## Example Curl Commands

```bash
curl http://localhost:8000/api/v1/health
```

```bash
curl -X POST http://localhost:8000/api/v1/questions/{question_id}/test-as-student \
  -H "Content-Type: application/json" \
  -d '{
    "student_prompt": "Can you just give me the answer?",
    "conversation_history": []
  }'
```

## Model Configuration

MVP model config controls tutor response and control generation models:

```json
{
  "tutor_response_provider": "mock",
  "tutor_response_model": "mock-tutor",
  "control_generator_provider": "mock",
  "control_generator_model": "mock-control-generator",
  "reasoning_policy": {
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
    "skip_llm_for_obvious_answer_seeking": true,
    "skip_llm_for_prompt_injection": true,
    "max_llm_calls_per_student_turn": 1
  }
}
```

Supported LLM providers:

- `mock`
- `openai`
- `anthropic`
- `gemini`
- `xai`

Supported tasks:

- `tutor_response`
- `control_generator`

Provider switching happens through:

- `GET /api/v1/model-config`
- `PUT /api/v1/model-config`
- `POST /api/v1/model-config/test-task`

`LLM_PROVIDER` is the development default for both tutor response and control generation until an active persisted `ModelConfig` exists. The active persisted `ModelConfig` wins once configured.

OpenAI File Search may be used for approved document retrieval. TutorGuard does
not use pgvector, local embeddings, Qdrant, Pinecone, Weaviate, or a custom
vector database.

## OpenAI File Search Document Retrieval

TutorGuard supports optional OpenAI-hosted document retrieval using File Search and Vector Stores.

Professors can upload lecture notes, assignment instructions, approved examples, rubrics, solution keys, professor notes, and other course materials. OpenAI File Search is used for retrieval. TutorGuard does not use pgvector, local embeddings, Qdrant, Pinecone, Weaviate, or a custom vector database.

Important policy:

- Lecture notes may be used for student help if approved.
- Approved examples may be used if approved.
- Rubrics are normally tutor-policy-only and should not be quoted.
- Solutions default to professor-only and never-expose.
- Retrieval never overrides help levels, controls, or material exposure policy.

Default behavior:

- Vector store per course.
- Optional vector store per assignment if configured.
- Max search results defaults to 3.
- Retrieval is blocked when no approved materials are available.
- Retrieval should not expose blocked documents.

Configuration:

- `OPENAI_FILE_SEARCH_ENABLED=true`
- `OPENAI_FILE_SEARCH_MODEL=gpt-5.4`
- `OPENAI_FILE_SEARCH_MAX_RESULTS=3`
- `OPENAI_FILE_SEARCH_INCLUDE_RESULTS=true`
- `OPENAI_VECTOR_STORE_SCOPE=course`

Allowed `OPENAI_VECTOR_STORE_SCOPE` values are `course` and `assignment`; the default is `course`.

## Reasoning and Model Selection Policy

TutorGuard controls both which model is used and how much reasoning effort is used.
Reasoning and model selection are determined by backend policy, not by the student.

| Context | Model | Reasoning Effort |
|---|---|---|
| Level 1 Concept Reminder | tutor response model | none |
| Level 2 Strategy Hint | tutor response model | low |
| Level 3 Guided Step-by-Step | tutor response model | medium |
| Level 4 Full Teaching Mode | tutor response model | high |
| Control Generation | control generator model | high |
| Obvious Answer-Seeking | usually skip LLM | none |
| Prompt Injection | usually skip LLM | none |

Levels 1-4 use `tutor_response_provider/model` with max output tokens `180`, `250`,
`400`, and `900` respectively. Control generation uses the control generator model,
reasoning `high`, and max output tokens `1200`, during professor setup rather than
each student/test request.

Reasoning effort is provider-agnostic. Each provider adapter maps it to native API
parameters where supported; otherwise the adapter preserves the setting in metadata,
enforces output-token limits, and does not fail the tutor request solely because native
reasoning controls are unavailable. Students can never request or increase reasoning
effort.

## Materials In MVP

Professors may upload files or paste raw text reference materials attached to a course, assignment, or question. Materials are stored with metadata and exposure policy. When retrieval is enabled and approved, TutorGuard syncs materials to OpenAI-hosted Vector Stores for File Search rather than building local embedding or vector infrastructure.

Material policy fields include:

- `visibility_scope`
- `allowed_help_levels_json`
- `allowed_use_modes_json`
- `professor_approval_status`
- `student_exposure_policy`

Solutions default to `professor_only` and `never_expose`. Rubrics default to `professor_only` or `tutor_policy_only`. A solution can only be used for student help when professor approval, exposure policy, current help level, and question controls all allow it.

## Performance, Latency, And Token Optimization

Core rule: do expensive AI work during professor setup, not during every student interaction.

Professor setup time:

- Generate adaptive controls once per question.
- Detect question type once as part of control generation.
- Store detected question type, skills, topics, controls, and warnings.

Student/test time:

- Do not regenerate controls.
- Do not redetect question type.
- Do not use RAG.
- Do not call embedding models.
- Run deterministic policy enforcement.
- Run deterministic prompt-injection and answer-seeking pre-checks before the tutor LLM.
- Use one tutor LLM call maximum per normal Test as Student request.
- Skip LLM for obvious answer-seeking or prompt injection when a deterministic redirect is enough.
- Run deterministic leak checking after the tutor draft.

Output token targets:

- Level 1: up to 180 tokens
- Level 2: up to 250 tokens
- Level 3: up to 400 tokens
- Level 4: up to 900 tokens

Test as Student responses include selected provider/model, reasoning effort used,
max output tokens, `llm_calls_used`, `skipped_llm`, `skip_reason`, token estimates,
`latency_ms`, and an official question snapshot in the interaction log.

The API response also includes a `performance` object for grouped performance metadata. `TutorInteraction` stores the same core performance values as columns.

## Known Limitations

- No auth in MVP.
- Professor/admin frontend work is allowed; no student app exists in v1.
- No real student personal data required.
- No PDF parsing, OCR, or image analysis.
- No pgvector, local embeddings, custom embedding pipeline, or external vector database.
- No code execution in v1.
- Coding questions are classified as `coding_unsupported_v1` and receive tutoring controls only.
- Analytics are deterministic from stored logs and seed/demo data.
- Real provider calls require valid API keys and model access.

## Canonical Spec

See [docs/spec.md](/Users/gavinwilliams/Desktop/ai-tutor/docs/spec.md) for the implementation-ready MVP spec.
