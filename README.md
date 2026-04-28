# TutorGuard

TutorGuard is a professor/admin MVP for configuring AI homework tutoring behavior.

## Repository Layout

```text
backend/
  app/          FastAPI app, services, schemas, database models, migrations
  tests/        Backend pytest suite
  scripts/      Backend utility/manual QA scripts
  Makefile      Backend-local commands

frontend/
  src/          Professor/admin Vite app

docs/
  spec.md       Product/backend spec
  DESIGN_DNA.md Frontend design DNA
```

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

Active help levels:

1. Concept Reminder
2. Strategy Hint
3. Guided Step-by-Step
4. Full Teaching Mode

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
- computed without an analytics LLM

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

## API Versioning

MVP API routes live under `/api/v1`. `GET /api/v1/health` is the canonical health route. `GET /api/health` may exist as an optional non-MVP compatibility/ops endpoint for deployment checks.

## Common Commands

Backend commands can be run from the repo root:

```bash
make install
make dev
make migrate
make seed
make test
make lint
```

The frontend runs from its own package:

```bash
cd frontend
npm run dev
npm run test
```

For backend-specific setup notes, see `backend/README.md`. For frontend implementation work, read `docs/DESIGN_DNA.md` first.
