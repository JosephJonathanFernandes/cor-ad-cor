---
trigger: glob
globs: "app/**/*.py"
description: "FastAPI, service, SQLite, and LLM-router conventions for the Cor ad Cor backend."
---

# Backend & API Conventions

## Routes (`app/main.py`)

- Every route lives inside `create_app()`; dependencies come from `Depends(get_service)` and `Depends(get_synthesizer)`.
- Declare specific paths before parameterized ones (`/api/v1/ccc/plan` before `/api/v1/ccc/{paragraph}`).
- Validate input with Pydantic v2 models and `Field(min_length=..., max_length=...)`; do not hand-parse request bodies.
- Map domain failures to HTTP: `ValueError` -> 422, missing rows -> 404, exhausted providers / offline miss -> 503, using `HTTPException(detail=...)`.
- Expensive routes (LLM, TTS) must be added to `_RATE_LIMITED_PREFIXES` in `app/middleware.py`.
- LLM-backed flows need both a sync route and an SSE `/stream` route that goes through `_sse_streaming_response`.

## Services (`app/services/`)

- Keep orchestration in `CompanionService` or a small focused service module; routes should stay thin.
- The pastoral crisis check must run before any LLM call in check-in, examen, confession-prep, and lectio flows.
- In streaming flows, `_extract_text(strip=False)` preserves spaces between chunks; never strip individual chunks.

## SQLite (`app/memory/journal.py`)

- Use `with self._connection() as conn:` so the handle always closes; never call `sqlite3.connect` directly elsewhere.
- Writes require `conn.commit()`. Convert rows through `_row_to_*` helpers and return frozen dataclasses.
- Defensive parsing of stored JSON columns is mandatory (`_load_json_list`).

## LLM router (`app/llm/router.py`)

- Never log API keys or prompts containing user reflections. `LLMResult` must never carry secrets.
- Keep key rotation, cooldown, and Gemini fallback behavior intact.
- The CCC index validates its embedding signature (`index_meta.json`); do not bypass that check.

## Configuration

- New settings belong in `Settings` (`app/config.py`) with a safe default and an `.env.example` entry.
- Paths use `pathlib.Path`; cache writes are atomic and non-fatal.
