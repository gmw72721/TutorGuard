# Remove Old Level 1 And Renumber Help Levels

Date: 2026-04-28

## 1. Why This Change Exists

TutorGuard removed the former lowest help level because the product now starts at academic concept support. The removed old Level 1 was "Study Process / Motivation Only", a non-academic boundary that only allowed study-process or encouragement-style help. The new minimum is Level 1 Concept Reminder, which still has strict anti-cheating boundaries but can explain general concepts.

The result is a simpler four-level professor/admin model with no separate mini-model path for the removed behavior.

## 2. Level Mapping

| Previous stored value | Previous meaning | New stored value | New meaning |
|---:|---|---:|---|
| 1 | Study Process / Motivation Only | 1 | Concept Reminder |
| 2 | Concept Reminder | 1 | Concept Reminder |
| 3 | Strategy Hint | 2 | Strategy Hint |
| 4 | Guided Step-by-Step | 3 | Guided Step-by-Step |
| 5 | Full Teaching Mode | 4 | Full Teaching Mode |

Existing records with the removed lowest value are migrated to new Level 1 because there is no lower active academic-help level.

## 3. New Level Definitions

- Level 1 Concept Reminder: general concept help only; no work checking, exact mistake correction, problem-specific next step, substitution, arithmetic, final answer, or worked solution. Reasoning `none`, max output tokens `180`.
- Level 2 Strategy Hint: strategy-level help only; must never discuss worked steps, one-step guidance, substitution, arithmetic, exact checking, final answers, or full solutions. Reasoning `low`, max output tokens `250`.
- Level 3 Guided Step-by-Step: one meaningful next step at a time; no full solution dump or multiple steps at once. Reasoning `medium`, max output tokens `400`.
- Level 4 Full Teaching Mode: full explanation, final answer, and full solution only when question controls allow; answer-only responses remain blocked unless explicitly allowed. Reasoning `high`, max output tokens `900`.
- Control Generation: reasoning `high`, max output tokens `1200`.

## 4. Files Changed

Core backend:

- `backend/app/db/models.py`
- `backend/app/db/migrations/versions/0001_initial_schema.py`
- `backend/app/db/migrations/versions/0002_reasoning_model_policy.py`
- `backend/app/db/migrations/versions/0003_repair_reasoning_model_policy_columns.py`
- `backend/app/db/migrations/versions/0009_remove_old_level_1_renumber_levels.py`
- `backend/app/schemas/assignment.py`
- `backend/app/schemas/question.py`
- `backend/app/schemas/policy.py`
- `backend/app/schemas/tutor.py`
- `backend/app/schemas/analytics.py`
- `backend/app/schemas/material.py`
- `backend/app/schemas/model_config.py`
- `backend/app/services/reasoning_policy.py`
- `backend/app/services/model_config.py`
- `backend/app/services/policy_engine.py`
- `backend/app/services/tutor_orchestrator.py`
- `backend/app/services/intent_analysis.py`
- `backend/app/services/policy_leak_checker.py`
- `backend/app/services/control_generator.py`
- `backend/app/services/llm/mock.py`
- `backend/app/services/llm/task_smoke_test.py`
- `backend/app/services/analytics.py`
- `backend/app/services/analytics_recommendations.py`
- `backend/app/services/analytics_misconceptions.py`
- `backend/app/seed/demo_seed.py`
- `backend/scripts/openai_manual_qa.py`

Frontend:

- `frontend/src/types/tutorguard.ts`
- `frontend/src/lib/apiClient.ts`
- `frontend/src/lib/demoData.ts`
- `frontend/src/components/tutorguard/HelpLevelSelector.tsx`
- `frontend/src/components/tutorguard/HelpLevelBadge.tsx`
- `frontend/src/pages/CourseBuilder.tsx`
- `frontend/src/pages/DashboardCreateAssignmentModal.tsx`
- `frontend/src/pages/QuestionPolicyEditor.tsx`
- `frontend/src/pages/TestSimulator.tsx`
- `frontend/src/pages/ModelSettings.tsx`
- `frontend/src/App.smoke.test.tsx`

Tests and docs:

- Backend tests for API validation, model config, reasoning policy, policy engine, leak checker, control generation, tutor orchestration, analytics, and seed behavior were updated.
- `README.md`
- `AGENTS.md`
- `backend/README.md`
- `backend/tutorguard.egg-info/PKG-INFO`
- `docs/spec.md`
- `docs/TODO.md`
- `docs/audit/CURRENT_STATE_AUDIT.md`
- `docs/performance/TODO.md`
- `docs/debug/LEVEL_1_OVERHELP_ROOT_CAUSE.md`
- `docs/debug/LEVEL_2_OVERHELP_ROOT_CAUSE.md`

## 5. Data Migration Behavior

Alembic migration `0009_remove_old_level_1` maps assignment defaults and question overrides with the table above.

Question control policy JSON is migrated for numeric threshold fields:

- `blocked_below_level`
- `requires_help_level_at_least`
- `metadata.forbidden_without_level`

Material `allowed_help_levels_json` values are mapped, deduplicated, and sorted.

Model config reasoning policy is normalized to the four-level policy and the legacy separate Level 1 provider/model columns are dropped when present.

Historical `TutorInteraction` rows are preserved with their originally logged effective/applied values. This keeps audit records intact. Analytics and UI labels use the active four-level labels for new data; old historical rows may still contain legacy numeric values if they were created before this migration.

## 6. Tests Added Or Updated

- Validation now accepts only help levels 1-4 for assignments, question overrides, policy decisions, test-as-student responses, analytics summaries, and material allowed levels.
- API tests reject level 5.
- Reasoning policy tests assert Level 1/2/3/4 use `none`/`low`/`medium`/`high` and token caps `180`/`250`/`400`/`900`.
- Policy engine tests assert new Level 1 concept-only boundaries, Level 2 no-step strategy boundaries, Level 3 one-step guidance, Level 4 control-bounded final answers, and answer-seeking downgrades to the new minimum.
- Leak checker tests assert concept-level over-disclosure, strategy-level step leakage, guided-level solution dumps, and full-teaching control violations are caught.
- Control generator tests assert four-level thresholds and high-reasoning control generation.
- Tutor orchestration tests assert the new prompt sections, model selection, skip behavior for obvious answer-seeking/prompt injection, and leak replacement reasons.
- Frontend smoke tests assert four help-level UI behavior and absence of the removed card/settings.

## 7. Verification

Commands run during this migration:

- `make install`: passed after approved network access installed declared backend test dependencies.
- `../.venv/bin/python -m pytest tests/test_control_generator.py tests/test_policy_engine.py tests/test_policy_leak_checker.py tests/test_model_config.py tests/test_reasoning_policy_qa.py tests/test_tutor_orchestrator.py` from `backend/`: passed, `128 passed`.
- `make test`: passed, `209 passed`.
- `make lint`: passed.
- `make migrate`: failed in the sandbox because local PostgreSQL access was blocked with `Operation not permitted`.
- `make migrate` with approved local DB access: failed because no PostgreSQL server was listening on localhost port `5432`.
- `docker compose up -d postgres` from `backend/`: failed because Docker daemon/socket was unavailable.
- `DATABASE_URL=sqlite:////tmp/tutorguard_migration_check.db ../.venv/bin/python -m alembic upgrade head`: failed because existing migrations use PostgreSQL `JSONB`, which SQLite cannot compile.
- `../.venv/bin/python -m alembic heads` from `backend/`: passed with single head `0010_openai_file_search`.
- `npm run lint` from `frontend/`: passed.
- `npm run test` from `frontend/`: passed, `23 passed`.
- `npm run build` from `frontend/`: passed.
- Stale-reference sweep excluding this migration note, generated dependency folders, Python caches, and SVG path data: passed with no matches.

Full backend/frontend verification is recorded here after final checks:

- Full backend tests and lint passed.
- Frontend lint, tests, and production build passed.
- Live Alembic upgrade could not be completed in this environment because PostgreSQL/Docker was unavailable. The migration graph check passed.

## 8. Remaining Caveats

- Historical interactions are not rewritten, so pre-migration audit data can contain legacy numeric values.
- The removed lowest behavior is documented only in this migration note as historical context.
- No RAG, embeddings, auth, student app, new model training, or new LLM feature was added.
