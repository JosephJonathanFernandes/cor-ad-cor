---
name: add-companion-feature
description: Adds a feature end-to-end to Cor ad Cor (content module, service, FastAPI route, PWA card, tests, docs). Use when asked to add a devotion, prayer, reading plan, Bible tool, journal capability, or any new API/UI feature. Don't use for pure bug fixes or config-only changes.
---

# Add a Companion Feature End-to-End

Follow the existing layering. Read `AGENTS.md` and the matching rule in `.agents/rules/` first.

## 1. Content or data source

- Add `app/data_sources/<topic>.py` with frozen dataclasses, `to_dict()` via `asdict`, and a getter function.
- Static content must be authentic Catholic material: real Scripture references and real CCC paragraph numbers.
- If it is external data, cache it under the configured `Settings` path and degrade gracefully offline.

## 2. Local state (only if needed)

- Add a table in `JournalStore._init_schema()` (`app/memory/journal.py`) with `CREATE TABLE IF NOT EXISTS`.
- Add a frozen dataclass, a `_row_to_*` converter, and methods using `with self._connection() as conn:` (never a bare `sqlite3.connect`).
- Always `conn.commit()` on writes and return typed objects, not raw rows.

## 3. Service layer

- Pure assembly logic goes in `app/services/` (see `ccc_plan.py`, `nt_plan.py`, `rhythm.py`).
- LLM flows and guardrails go in `app/services/companion.py`; keep the crisis check before any generation.

## 4. API

In `app/main.py`:

- Import the module and add Pydantic request models with `Field(...)` limits.
- Add route(s) inside `create_app()`, before any conflicting parameterized route (for example `/api/v1/ccc/plan` must precede `/api/v1/ccc/{paragraph}`).
- Use `Depends(get_service)` for the service and raise `HTTPException` with a clear `detail` for 404/422/503.
- Add a prefix to `_RATE_LIMITED_PREFIXES` in `app/middleware.py` if the route calls an LLM or TTS.
- For LLM flows, provide both a sync route and an SSE `/stream` route.

## 5. PWA

- `app/static/index.html`: add a card/form with stable ids inside the right source pane or companion tab.
- `app/static/app.js`: add each id to the `els` map, a loader using `cachedJson(`/api/v1/...`)`, rendering through `escapeHtml`, and delegated event listeners (not per-render listeners where possible).
- Call the loader from `init()` or the relevant tab switch.
- `app/static/styles.css`: reuse existing classes first; add a new block only for a genuinely new component.
- Do not introduce frameworks or a build step.

## 6. Tests

- Add `tests/test_<feature>.py`.
- Build the service with `Settings(...)` pointing at `tmp_path` and `LocalDeterministicEmbeddings` (copy the helper pattern from `tests/test_quality_hardening.py`).
- Cover the data module directly, the API happy path, and one failure path (404/422/offline).
- Never use the network or the real database.

## 7. Finish

- Update `README.md`, `CHANGELOG.md`, and `__version__` in `app/__init__.py`.
- Run the `run-quality-gates` skill.
- For UI changes, run the `verify-pwa-in-browser` skill and clean up any test rows you created.
