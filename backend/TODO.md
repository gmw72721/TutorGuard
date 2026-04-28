# TutorGuard Phased TODO

This checklist reflects the clarified v1 MVP: FastAPI backend plus professor/admin frontend, external LLM providers, no RAG, no embeddings, no pgvector, no auth, and no student app.

## Phase 0 - Documentation And Scope Alignment

- [x] Inspect existing repository.
- [x] Create backend directory scaffold.
- [x] Create README.md.
- [x] Create AGENTS.md.
- [x] Create phased TODO checklist.
- [x] Capture initial risks and missing details.
- [x] Decide API versioning strategy: all MVP endpoints under `/api/v1`.
- [x] Decide canonical ID type: UUID v4 strings for public API IDs.
- [x] Decide adaptive-control count: 3 to 10 controls, AI-selected count.
- [x] Remove RAG, embeddings, pgvector, vector retrieval, material chunking, and embedding providers from the MVP docs.
- [x] Define soft-delete behavior.
- [x] Define nuanced material policy.
- [x] Define conversation history schema.
- [x] Define repeated answer-seeking behavior.
- [x] Define performance and token optimization rules.
- [x] In the next implementation pass, remove stale scaffold files that reference RAG or embeddings.

## Phase 1 - Project Foundation

- [x] Add Python packaging and dependency management.
- [x] Add FastAPI app entrypoint.
- [x] Add settings/env loading.
- [x] Add CORS config from env.
- [x] Add logging and shared error types.
- [x] Add Docker Compose for PostgreSQL only.
- [x] Add Makefile commands.
- [x] Add Alembic setup.
- [x] Add `.env` loading docs and validation.

## Phase 2 - Database And Schemas

- [x] Add SQLAlchemy models using UUID primary keys.
- [x] Add `deleted_at` and `deleted_reason` to soft-delete models.
- [x] Add Alembic migration for all MVP tables.
- [x] Add Pydantic schemas for API requests/responses.
- [x] Add material policy fields.
- [x] Add performance metadata fields to `TutorInteraction`.
- [x] Add repeated answer-seeking count fields to `TutorInteraction`.
- [x] Add timestamp and validation conventions.
- [x] Implement soft-delete cascade behavior for Course, Assignment, and Question.

## Phase 3 - LLM Providers And Model Config

- [x] Add LLM provider interface.
- [x] Add deterministic mock LLM provider.
- [x] Add OpenAI, Anthropic, Gemini, and xAI real HTTP wrappers.
- [x] Add LLM provider factory.
- [x] Add model config storage and endpoints.
- [x] Add provider list endpoint.
- [x] Add provider LLM smoke-test endpoint.
- [x] Ensure no embedding provider code is part of v1 implementation.

## Phase 4 - Policy And Safety Core

- [x] Implement help-level policy matrix.
- [x] Implement effective help-level calculation.
- [x] Implement control validation, including 3 to 10 count and snake_case keys.
- [x] Implement controlled vocabulary handling.
- [x] Implement answer-seeking fallback heuristics.
- [x] Implement prompt-injection fallback heuristics.
- [x] Implement repeated answer-seeking downgrade rules.
- [x] Implement deterministic policy engine.
- [x] Implement leak checker and safe redirect replacement.
- [x] Add focused policy and leak-check tests.

## Phase 5 - Adaptive Controls And Intent Flow

- [x] Implement adaptive control generator service.
- [x] Generate controls once during professor setup.
- [x] Store detected question type, confidence, skills, topics, controls, and warnings.
- [x] Add mock question-type/control generation.
- [x] Add coding-unsupported classification.
- [x] Implement tutor-model intent analysis flow.
- [x] Add deterministic fallback intent analysis.
- [x] Add structured-output parsing and validation.
- [x] Add tests for algebra, essay, multiple choice, coding, answer-seeking, prompt injection, and control vocabulary.

## Phase 6 - Materials Without RAG

- [x] Add raw text material endpoints.
- [x] Implement material type defaults.
- [x] Implement `visibility_scope`.
- [x] Implement `allowed_help_levels_json`.
- [x] Implement `allowed_use_modes_json`.
- [x] Implement `professor_approval_status`.
- [x] Implement `student_exposure_policy`.
- [x] Ensure materials are not automatically inserted into tutor prompts.
- [x] Add tests for lecture notes, rubrics, solutions, approved examples, and explicit solution exposure policy.

## Phase 7 - Tutor Orchestration And APIs

- [x] Implement `/api/v1` routing.
- [x] Implement CRUD routes for courses, assignments, questions, and materials.
- [x] Implement question policy routes.
- [x] Implement Test as Student pipeline.
- [x] Validate `conversation_history`.
- [x] Add deterministic pre-checks before tutor LLM calls.
- [x] Skip LLM for Level 1 when appropriate.
- [x] Skip LLM for obvious cheating/prompt injection when safe.
- [x] Use one tutor LLM call maximum per normal request.
- [x] Log `TutorInteraction` rows with performance metadata.
- [x] Implement interaction lookup routes.
- [x] Implement deterministic analytics routes.
- [x] Confirm Swagger/OpenAPI exposes all required routes.

## Phase 8 - Seed Data And Full Test Pass

- [x] Create demo seed script.
- [x] Seed one course, two assignments, at least eight question types, material examples, controls, and sample interactions.
- [x] Add API test coverage.
- [x] Add orchestration tests.
- [x] Add material policy tests.
- [x] Add soft-delete tests.
- [x] Add analytics tests.
- [x] Run `make test`.
- [x] Run `make lint`.
- [x] Update README and AGENTS.md with actual commands.

## Removed From MVP

- RAG service.
- Chunking service.
- Embedding providers.
- pgvector.
- MaterialChunk model.
- Vector search and similar-problem retrieval.
- `POST /api/v1/materials/{material_id}/index`.
- `POST /api/v1/questions/{question_id}/retrieve-context`.
- Provider embedding test endpoint.
- RAG, embedding, vector filtering, and pgvector tests.

## Resolved Spec Clarifications

- API routes are versioned under `/api/v1`.
- Public IDs are UUID v4 strings.
- Main business objects use soft deletes.
- Controls are 3 to 10 per question, with the AI choosing the count.
- Control keys use normalized snake_case vocabulary.
- Materials have nuanced policy metadata instead of a single approval boolean.
- `conversation_history` shape, limits, and policy priority are defined.
- Repeated answer-seeking downgrade rules are defined.
- Level 1 and obvious cheating can skip LLM when safe.
- Test as Student response includes performance metadata.
- Docker Compose only needs PostgreSQL.

## Remaining Risks And Missing Details

- No auth in MVP is acceptable for local/admin demos but unsafe for deployed use.
- Real provider wrappers are implemented and require API keys; mock remains complete and deterministic for tests.
- Provider structured-output behavior differs by vendor; JSON validation and fallback behavior need careful design before real API use.
- Leak checker phrase matching can create false positives and false negatives, especially in math and multiple-choice questions.
- Material size limits and upload validation are not yet defined.
- Analytics response shape includes misconceptions, but misconception extraction depends on logged intent metadata quality.
- Stale placeholder files for removed RAG/embedding modules were removed in the first implementation pass.
