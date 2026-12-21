# AGENTS.md

Guidance for AI coding agents (OpenCode, Antigravity, and compatible tools) working in this repository.

## What this is

**Cor ad Cor**: a local-first Catholic daily companion. A FastAPI backend plus a dependency-free PWA (vanilla HTML/CSS/JS), local SQLite personal data, and optional Telegram delivery and edge-tts voice notes. One app, not a monorepo.

## Commands (run from the repo root)

Windows PowerShell commands are shown; on POSIX (CI runs Ubuntu, Python 3.12) drop `.venv\Scripts\`.

| Task | Command |
| --- | --- |
| Install | `python -m venv .venv` then `.venv\Scripts\pip install -r requirements-dev.txt` |
| Run | `.venv\Scripts\python run.py` (auto-picks a free port from 8010) |
| Lint | `.venv\Scripts\python -m ruff check .` |
| Types | `.venv\Scripts\python -m mypy` |
| Tests | `.venv\Scripts\python -m pytest -q --cov=app --cov-report=term` |
| Starter CCC index | `.venv\Scripts\python scripts\ingest_ccc.py` |
| Full CCC corpus | `.venv\Scripts\python scripts\fetch_ccc_full.py` (network) |
| Docker | `docker compose up --build` |

Deeper verification: `.venv\Scripts\python scripts\smoke_api.py` (every API route and write roundtrip on a throwaway database) and `.venv\Scripts\python scripts\check_dom_ids.py` (JS id references vs `index.html`).

## Architecture map

- `app/main.py` - `create_app()` factory and all FastAPI routes; the module-level `app` is what uvicorn serves.
- `app/config.py` - pydantic-settings `Settings`; environment values come from `.env`.
- `app/services/` - orchestration: `companion.py` (flows, guardrails), `ccc_plan.py`, `nt_plan.py`, `rhythm.py`.
- `app/data_sources/` - liturgy, calendar/obligations, Scripture, prayers, rosary, hours, seasons, devotions, examination, litanies, novenas.
- `app/rag/` - CCC loader, FAISS index, citation verifier.
- `app/llm/router.py` - 4-key Groq rotation with Gemini fallback.
- `app/memory/journal.py` - local SQLite: journal, bookmarks, intentions, novenas, custom prayers, plan progress.
- `app/delivery/` - Telegram bot, scheduled reminders, edge-tts audio.
- `app/static/` - the PWA; `app.js` is vanilla JS with no build step.
- `scripts/` - ingestion and ops scripts; `tests/` - pytest suite; `data/` - CCC corpus, FAISS index, caches, journal DB.

## Critical invariants

1. **Never weaken the pastoral crisis guardrail.** `detect_distress_signal` / `PASTORAL_CRISIS_RESPONSE` in `app/prompts/companion.py` and their call sites must keep escalating to real-world help.
2. **Never invent Catechism citations or quotes.** Every `[CCC §N]` must exist in the index; `app/rag/verifier.py` checks this.
3. **Personal data stays local.** Never log reflections, confessions, intentions, or API keys. `.env` and `data/{journal,cache,index}` are gitignored.
4. **The frontend is dependency-free.** No frameworks or build step; register new elements in the `els` map and escape all user text with `escapeHtml` before `innerHTML`.
5. **New expensive routes must be rate-limited** by adding their prefix to `_RATE_LIMITED_PREFIXES` in `app/middleware.py`.
6. **The CCC index records its embedding signature** (`index_meta.json`, written whenever the index is rebuilt); switching `EMBEDDING_PROVIDER` rebuilds it automatically. Do not remove that check.
7. **Tests never touch the network or the real database.** Use `offline=True` or monkeypatched fetchers, and a `Settings(...)` pointing at `tmp_path`.
8. **Version is single-sourced** in `app/__init__.py`; bump it together with CHANGELOG and README when releasing.

## Gotchas

- Windows: always close SQLite connections (use `JournalStore._connection()`); cache writes use unique temp files plus `os.replace`.
- Empty `groq_keys` / `gemini_api_key` is a supported mode: "Preview Mode" returns grounded deterministic previews, and tests rely on it.
- Streaming chunks preserve whitespace; strip only complete responses (`_extract_text(..., strip=False)` for streams).
- US holy-day/abstinence rules are region-specific; keep the diocese disclaimer.
- PowerShell prints native stderr as `RemoteException` even when git succeeds; check the actual `.. main -> main` line.
- CI (`.github/workflows/ci.yml`) installs `requirements-dev.txt`, builds the starter CCC index, then runs `ruff` -> `mypy` -> `pytest --cov-fail-under=75`. Lint, type, and coverage settings live in `pyproject.toml`.
- `pre-commit` is configured (`.pre-commit-config.yaml`) but not installed by `requirements-dev.txt`; install it separately to use the hooks.
