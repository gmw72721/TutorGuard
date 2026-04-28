# TutorGuard Current State Audit

Updated: 2026-04-27

## Summary

TutorGuard now has the requested backend + professor/admin frontend audit fixes in place without adding RAG, embeddings, pgvector, auth, a student-facing app, a new LLM, or analytics LLM behavior.

As of 2026-04-28, TutorGuard uses four active help levels: Concept Reminder, Strategy Hint, Guided Step-by-Step, and Full Teaching Mode. The removed legacy lowest level is covered in `docs/migrations/REMOVE_OLD_LEVEL_1_RENUMBER_LEVELS.md`.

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

MVP API routes remain under `/api/v1`. `GET /api/v1/health` is canonical. `GET /api/health` remains available and is documented as an optional non-MVP compatibility/ops endpoint.

## Audit Items

| Item | Status after fix | Files changed | Verification | Remaining caveats |
|---|---|---|---|---|
| 1. No unversioned MVP routes | Resolved. `/api/v1/health` is canonical; `/api/health` is documented as optional compatibility/ops, not MVP contract. | `README.md`, `backend/README.md`, `backend/tests/test_api.py` already covered both routes. | `make test`; `../.venv/bin/python -m alembic upgrade head` | `/api/health` intentionally remains for ops compatibility. |
| 2. `/assignments/:assignmentId` route | Resolved. Route renders a standalone Assignment Detail page with title, description, course link, default help selector, policy summary, question table, warnings summary, save, add question, view course, and test selected question actions. | `frontend/src/App.tsx`, `frontend/src/pages/AssignmentDetail.tsx`, `frontend/src/lib/apiClient.ts`, `frontend/src/lib/demoData.ts` | `npm run test`; `npm run build` | Course Builder now links assignment cards to the detail route and includes inline default-help save controls. |
| 3. Frontend test/UI smoke coverage | Resolved. Added Vitest + React Testing Library + jsdom smoke tests for core routes, simulator metadata, model save, assignment help-level save, and absence of RAG/embedding settings. | `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts`, `frontend/src/test/setup.ts`, `frontend/src/App.smoke.test.tsx` | `npm run test` | Tests are smoke-level, not pixel/layout tests. |
| 4. Migration clean-start verification and repair | Resolved. Made `0002_reasoning_model_policy` idempotent so clean databases no longer fail when `0001` already contains those columns. Verified migrations and seed on a temporary PostgreSQL database. | `backend/app/db/migrations/versions/0002_reasoning_model_policy.py` | `env DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/tutorguard_migration_check ../.venv/bin/python -m alembic upgrade head`; `env DATABASE_URL=... ../.venv/bin/python -m app.seed.demo_seed` | Requires local PostgreSQL access for live verification. Temporary database was dropped after the check. |
| 5. Demo mode fallback if backend unavailable | Resolved. Added `VITE_DEMO_MODE=true` support, backend-failure fallback to demo data, local/demo mutation behavior, and a visible “Demo data active” indicator. | `frontend/src/lib/apiClient.ts`, `frontend/src/lib/demoData.ts`, `frontend/src/components/layout/AppShell.tsx`, `frontend/src/types/tutorguard.ts` | `npm run test`; `npm run build` | Backend failures fall back to local/demo data and are disclosed by the global banner; demo saves are local only. |
| 6. Complete simulator metadata display | Resolved. Simulator details now show provider, model, reasoning, max tokens, LLM calls, skip status/reason, token estimates, latency, help levels, downgrade fields, tutoring stage/ceiling, concise flag, violation fields, answer-seeking counts, and collapsed disclosure/adaptive/policy/intent JSON. Backend also exposes top-level disclosure, concise, violation reason, and token estimate metadata. | `frontend/src/pages/TestSimulator.tsx`, `frontend/src/types/tutorguard.ts`, `backend/app/schemas/tutor.py`, `backend/app/services/tutor_orchestrator.py` | `npm run test`; `make test` | JSON detail sections are intentionally collapsed by default. |
| 7. Light-theme default alignment | Resolved by scope clarification. Docs now state dark and light modes are both acceptable. | `docs/TODO.md`, `docs/audit/CURRENT_STATE_AUDIT.md` | `npm run build`; docs review | The app still supports the existing theme toggle. |
| 8. Model Settings persistence | Resolved. Model Settings now loads via `GET /api/v1/model-config`, edits provider/model/reasoning policy fields, saves via `PUT /api/v1/model-config`, and shows loading/success/error/demo-local states. | `frontend/src/pages/ModelSettings.tsx`, `frontend/src/lib/apiClient.ts`, `frontend/src/lib/demoData.ts`, `frontend/src/types/tutorguard.ts` | `npm run test`; `npm run build`; `make test` | API keys are still not shown or editable in the frontend. |
| 9. Assignment default help-level persistence | Resolved. Assignment Detail and Course Builder can update assignment default help level locally, save via `PUT /api/v1/assignments/{assignment_id}`, refresh policy summaries, and preserve question overrides. | `frontend/src/pages/AssignmentDetail.tsx`, `frontend/src/pages/CourseBuilder.tsx`, `frontend/src/lib/apiClient.ts`, `frontend/src/lib/demoData.ts`, `frontend/src/types/tutorguard.ts` | `npm run test`; `npm run build` | Course Builder uses compact inline assignment cards; Assignment Detail is the full workflow page. |
| 10. Stale docs/design DNA path | Resolved. Updated docs to use `docs/DESIGN_DNA.md`, backend + professor/admin frontend scope, deterministic analytics, no auth/student app/RAG/embeddings/pgvector, and both theme modes acceptable. | `README.md`, `AGENTS.md`, `docs/DESIGN_DNA.md`, `docs/TODO.md`, `docs/performance/TODO.md`, `docs/spec.md`, `backend/README.md`, `backend/TODO.md`, `docs/audit/CURRENT_STATE_AUDIT.md` | Stale wording search across README/AGENTS/spec/TODO/performance/backend docs/design DNA. | Some docs intentionally mention RAG/embeddings/pgvector as explicit non-goals. |

## Commands Run

Backend:

```bash
make lint
pytest  # failed locally: zsh: command not found: pytest
make test
../.venv/bin/python -m alembic upgrade head  # first sandboxed attempt failed with localhost PostgreSQL Operation not permitted; rerun with approved local DB access passed
../.venv/bin/python -c "create temporary PostgreSQL database tutorguard_migration_check"
env DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/tutorguard_migration_check ../.venv/bin/python -m alembic upgrade head
env DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/tutorguard_migration_check ../.venv/bin/python -m app.seed.demo_seed
../.venv/bin/python -c "drop temporary PostgreSQL database tutorguard_migration_check"
```

Frontend:

```bash
npm install  # first attempt failed with ENOTFOUND under restricted network; rerun with approved network access passed
npm run lint
npm run build
npm run test
```

Other verification:

```bash
rg stale design-path/scope/theme/test phrases across README, AGENTS, spec, TODO, performance, backend docs, and design DNA
```

## Known Limitations

- Frontend smoke tests cover render/navigation/persistence behavior, not exact visual layout.
- Demo fallback intentionally stores changes locally and does not fake backend durability.
- `/api/health` remains as an optional compatibility/ops endpoint, outside the MVP API contract.
- Live migration verification requires access to a local PostgreSQL server.
