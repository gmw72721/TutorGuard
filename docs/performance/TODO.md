# TutorGuard Performance TODO

Performance-only pass. Preserve product behavior, API behavior, academic policy behavior, data model semantics, and the existing professor/admin UI meaning.

## Backend Analytics Intelligence

TutorGuard analytics are deterministic in the MVP.

No analytics LLM is used.

Analytics are computed from:
- TutorInteraction rows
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

Analytics must be:
- deterministic
- explainable
- safe to run without external API keys
- useful even with partial/missing JSON fields
- backend + professor/admin frontend scope

## Baseline Measurements

| Area | Metric | Before | After | Notes |
|---|---|---:|---:|---|
| Frontend | Framework | React 19 + React Router 7 + Vite 8 + TanStack Query | Same | From `frontend/package.json`. |
| Frontend | Dev command | `npm run dev` | Same | Runs Vite. |
| Frontend | Build command | `npm run build` | Same | Runs `tsc -b && vite build`. |
| Frontend | Production build output size | 818.08 kB uncompressed assets | 818.40 kB uncompressed assets | Total similar; initial JS is much smaller due route chunks. |
| Frontend | Largest JS chunk | 783.32 kB / 223.58 kB gzip | 366.59 kB / 106.78 kB gzip | Largest chunk is now lazy Analytics/Recharts. Initial app chunk is 244.13 kB / 77.84 kB gzip. |
| Frontend | Largest CSS chunk | 34.76 kB / 6.52 kB gzip | 34.32 kB / 6.43 kB gzip | Single stylesheet. |
| Frontend | Route-level code splitting exists | No | Yes | Major pages are lazy-loaded behind the AppShell. |
| Frontend | Demo data bundled globally | No large static demo arrays found | Same | Demo content appears API/seed-backed and page-local. |
| Frontend | Charts lazy loaded | No | Yes | Analytics page and Recharts are isolated in `Analytics-*.js`. |
| Frontend | Expensive pages render everything at once | Yes for interaction/material/course lists | Reduced | Interaction stats and course policy counts are memoized; list sizes remain demo-scale. |
| Backend | Framework | FastAPI + SQLAlchemy 2.x + Alembic | Same | From `backend/pyproject.toml`. |
| Backend | Test command | `pytest` / `python3 -m pytest` | Bundled Python 3.12 `python3 -m pytest` | System Python is 3.9 and below project requirement; bundled runtime passed. |
| Backend | Slowest endpoints by inspection/simple timing | Interactions, analytics, course/assignment summaries, Test as Student | Improved by inspection | Summary and analytics endpoints use narrow queries; recent answer-seeking count selects only needed columns. |
| Backend | Database access patterns | Sync SQLAlchemy session in FastAPI routes | Same | Added fixed-query summaries and targeted eager loading where detail context needs related rows. |
| Backend | Obvious N+1 query risks | Course and assignment summaries | Reduced further | Course/assignment summaries no longer hydrate child relationship graphs for counts. |
| Backend | Repeated serialization/computation risks | Analytics, interaction summaries, and recent answer-seeking count | Reduced further | Analytics and recent answer-seeking count no longer hydrate full interaction rows. |
| Backend | Test as Student deterministic LLM skips | Yes | Yes | Preserved answer-seeking, prompt injection, and official problem override skip paths. |
| Backend | API timing metadata exists | Partial | Yes | Test as Student metadata preserved; lightweight request duration debug logging added. |

## Frontend Audit Tasks

- [x] Identify frontend framework, routing, state, and API data-fetching patterns
- [x] Measure frontend production bundle size
- [x] Identify largest frontend dependencies and chunks
- [x] Check whether route-level code splitting exists
- [x] Check whether demo data is imported globally
- [x] Check whether charts are imported outside Analytics
- [x] Inspect expensive pages for render-all-at-once behavior
- [x] Confirm visual design remains aligned with TutorGuard Design DNA

## Backend Audit Tasks

- [x] Identify backend framework, database stack, and test command
- [x] Inspect Test as Student request path for unnecessary work
- [x] Verify official question is loaded from DB by `question_id`
- [x] Verify controls are stored and not regenerated during Test as Student
- [x] Verify deterministic answer-seeking checks happen before tutor LLM calls
- [x] Verify deterministic prompt-injection checks happen before tutor LLM calls
- [x] Verify obvious answer-seeking can skip LLM when a deterministic redirect is enough
- [x] Check provider calls for reasonable timeouts

## API Latency Tasks

- [x] Audit Test as Student request latency
- [x] Identify slowest endpoints by inspection or lightweight timing
- [x] Add or verify request duration logging middleware
- [x] Add or verify Test as Student performance metadata: `latency_ms`, `llm_calls_used`, `skipped_llm`, `skip_reason`
- [x] Avoid duplicate API requests on frontend navigation
- [x] Add reasonable frontend query stale times where safe

## Database Query Tasks

- [x] Inspect course, assignment, question, material, and interaction list queries
- [x] Avoid obvious N+1 query patterns in list/detail endpoints
- [x] Verify indexes on common foreign keys
- [x] Verify indexes on common soft-delete filters
- [x] Verify indexes on created-at sorting for interactions
- [x] Add Alembic migration for missing safe indexes if needed
- [x] Avoid returning unnecessary heavy raw text fields from list endpoints without breaking API contracts

## Bundle-Size Tasks

- [x] Lazy load major routes where safe
- [x] Keep AppShell/sidebar in the main bundle
- [x] Keep Analytics and Interactions out of the initial route bundle
- [x] Ensure Recharts is only loaded with Analytics if used
- [x] Avoid importing large demo arrays from the root app
- [x] Inspect Vite chunk output after optimizations

## Rendering/Re-Render Tasks

- [x] Memoize expensive filtered/sorted table data where useful
- [x] Avoid inline heavy objects/arrays/functions that trigger repeated child rendering
- [x] Use `React.memo` only for stable repeated rows/cards where useful
- [x] Avoid rendering large interaction JSON until the detail view is open
- [x] Keep skeleton/loading states panel-level and lightweight
- [x] Avoid complex virtualization for small demo lists

## Caching Tasks

- [x] Add frontend `staleTime` for stable resources where the existing data layer supports it
- [x] Avoid duplicate requests for the same resource
- [x] Invalidate only affected frontend resources after mutation where practical
- [x] Cache static backend model/provider config only if low-risk
- [x] Do not cache student-specific tutor responses
- [x] Do not cache policy decisions in a way that can survive professor edits incorrectly

## Build-Speed Tasks

- [x] Inspect Vite config for unnecessary complexity
- [x] Keep manual chunking minimal and documented if used
- [x] Avoid disabling meaningful checks for speed
- [x] Confirm frontend build remains successful
- [x] Confirm backend test runtime remains acceptable

## Test/Lint/Build Verification Tasks

- [x] Run backend tests
- [x] Run backend lint if available
- [x] Run migration check if available
- [x] Run frontend lint if available
- [x] Run frontend tests if available
- [x] Run frontend production build
- [x] Document any setup-related command failures exactly

## Before/After Notes

- Before: Frontend build produced one large eager JS chunk (`783.32 kB`, `223.58 kB gzip`) and loaded all pages including Analytics/Recharts from the initial bundle. Backend already returned Test as Student performance metadata and used deterministic skip paths, but summary routes had lazy relationship traversal and several common filter/sort indexes were missing.
- After: Frontend build now emits lazy page chunks; initial app JS is `251.26 kB` (`79.74 kB gzip`) instead of one `783.32 kB` JS bundle. Dashboard data fetches are panel-level instead of one all-or-nothing request, the dashboard requests only five interaction summaries, and the dashboard create-assignment modal is lazy-loaded in its own `3.28 kB` chunk. Backend summary routes use fixed, narrow count queries instead of hydrating child relationship graphs, analytics loads only the ORM columns its rich analytics pipeline needs, Test as Student loads assignment/course with the question, recent answer-seeking count selects only the JSON/reason columns it needs, common filter/sort indexes were added in `0005_add_performance_indexes`, composite parent/soft-delete indexes were added in `0006_add_composite_performance_indexes`, and request-duration debug logging was added. Verification passed for frontend build/lint and changed backend route/service checks. Migration graph has `0006_add_composite_performance_indexes` as head; SQLite/offline migration execution remains blocked by pre-existing PostgreSQL JSONB and offline-inspection migrations.

## Verification Notes

- `npm run build`: passed. Current output: initial `index-BSu0eyb_.js` `251.26 kB` / `79.74 kB gzip`; `Dashboard-CigcACOS.js` `13.17 kB` / `3.51 kB gzip`; lazy `DashboardCreateAssignmentModal-p6cbec5p.js` `3.28 kB` / `1.19 kB gzip`; `Analytics-CoPuk19b.js` `6.44 kB` / `1.85 kB gzip`; CSS `36.45 kB` / `6.75 kB gzip`.
- `npm run lint`: passed.
- `npm run test`: frontend smoke tests are defined with Vitest, React Testing Library, and jsdom.
- `python3 -m pytest` with system Python: failed because system Python is 3.9 and backend dependencies were unavailable (`ModuleNotFoundError: sqlalchemy`).
- Bundled Python 3.12 install: `/Users/gavinwilliams/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 -m pip install -e '.[dev]'` passed.
- Bundled Python 3.12 changed-surface backend tests: `69 passed in 1.11s`.
- Bundled Python 3.12 changed-surface ruff: passed.
- Backend-only third pass changed-surface tests: `69 passed in 0.90s`.
- Backend-only third pass changed-surface ruff: passed.
- `alembic heads`: passed with `0006_add_composite_performance_indexes (head)`.
- Fourth pass benchmark, before final backend/frontend edits, using in-memory SQLite/TestClient with 4 courses, 16 assignments, 80 questions, 90 interactions: courses median `2.020ms`; assignments `2.165ms`; full interactions `9.267ms`; dashboard interactions limit 5 `2.779ms`; analytics `10.862ms`.
- Fourth pass benchmark after final edits on the same benchmark shape: courses median `1.756ms`; assignments `1.813ms`; full interactions `7.134ms`; dashboard interactions limit 5 `2.190ms`; analytics `11.376ms`.
- Fourth pass changed-surface backend tests: `69 passed in 1.30s`.
- Fourth pass changed-surface backend ruff: passed.
- Fifth pass query-count benchmark before direct interaction summary select: courses median `1.854ms` / `3` queries; assignments `1.985ms` / `2` queries; full interactions `7.260ms` / `1` query; dashboard interactions limit 5 `2.386ms` / `1` query; analytics `11.448ms` / `2` queries. SQL time was tiny, so Python object construction/serialization was the main backend cost.
- Fifth pass benchmark after direct interaction summary select and analytics column-load narrowing: courses median `1.536ms`; assignments `1.515ms`; full interactions `4.730ms`; dashboard interactions limit 5 `1.543ms`; analytics `9.034ms`.
- Fifth pass full backend tests: `160 passed in 0.87s`; slowest test was OpenAPI generation at `0.14s`, followed by reasoning policy QA at `0.05s` and multi-level Test as Student at `0.04s`.
- Fifth pass full backend ruff: passed.
- Fifth pass frontend build: passed; initial app shell `251.26 kB` / `79.73 kB gzip`, dashboard chunk `13.17 kB` / `3.51 kB gzip`, create-assignment modal chunk `3.28 kB` / `1.20 kB gzip`.
- Fifth pass frontend tests: `15 passed` in Vitest.
- Sixth pass follow-up fix: reproduced Test as Student provider failure on a normal non-skip request. Backend now catches provider/network failures and returns a safe deterministic tutor response instead of a 500, preserving the DB-loaded official problem and stored policy. Test as Student also combines recent-answer-seeking and recent-interaction counts into one query and avoids the post-commit refresh query.
- Sixth pass OpenAI follow-up fix: OpenAI Responses payload now sends conversation history as plain text `message` items, which keeps previous tutor context while avoiding a second-turn formatting edge case when prior assistant messages are included.
- Sixth pass lightweight backend timing after fixes, using in-memory SQLite/TestClient with 4 courses, 16 assignments, 80 questions, and 40 interactions: courses median `1.574ms` / `3` queries; assignments `1.499ms` / `2` queries; dashboard interactions limit 5 `1.588ms` / `1` query; analytics `5.706ms` / `2` queries; Test as Student `1.968ms` / `4` queries. In backend actions, analytics is currently the slowest measured endpoint because the deterministic analytics service does the richest Python aggregation and response construction.
- Sixth pass full backend tests with durations: `161 passed in 1.53s`; slowest test was OpenAPI generation at `0.18s`, followed by reasoning policy QA at `0.12s`, all-help-level Test as Student at `0.08s`, and soft-delete interaction preservation at `0.06s`.
- Sixth pass focused provider/follow-up tests: `72 passed in 0.49s`.
- Sixth pass backend ruff: passed.
- Sixth pass frontend lint: passed.
- Sixth pass frontend tests: `15 passed` in Vitest.
- Sixth pass frontend build: passed; initial app shell `251.22 kB` / `79.71 kB gzip`, dashboard chunk `13.13 kB` / `3.50 kB gzip`, Test Simulator chunk `20.85 kB` / `4.55 kB gzip`.
- Bundled Python 3.12 full backend test suite after the second pass: failed in two pre-existing policy-engine behavior tests in `tests/test_policy_engine.py`; this pass did not edit policy behavior.
- Bundled Python 3.12 full ruff after installing latest dev dependencies: failed on existing line-length violations in policy/LLM files not touched by this pass.
- `alembic heads`: passed with `0005_add_performance_indexes (head)`.
- SQLite Alembic upgrade check: failed before new migration because existing initial migrations use PostgreSQL `JSONB`.
- Offline Alembic SQL generation: failed before new migration because existing migration `0003` inspects a live bind and cannot run against Alembic's offline mock connection.
