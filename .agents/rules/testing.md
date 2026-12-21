---
trigger: glob
globs: "tests/**/*.py"
description: "Pytest conventions for Cor ad Cor: isolated services, no network, deterministic fixtures."
---

# Testing Conventions

## Isolation

- Every test that needs the app builds its own `Settings(...)` with `ccc_index_dir`, `readings_cache_dir`, `scripture_cache_dir`, `journal_db_path`, and `audio_cache_dir` under `tmp_path`.
- Build the CCC index with `LocalDeterministicEmbeddings`; never load the real `data/index` or the real journal database.
- Use `create_app(service_override=service, rate_limit_per_minute=0)` for API tests.

## No network

- Pass `offline=True` for liturgical/calendar calls, or monkeypatch the fetch function (for example `scripture._fetch_remote`).
- Never call Vatican News, CalAPI, bible-api, Groq, Gemini, or edge-tts from a test.
- Fake TTS with an injected async synthesizer that writes bytes to a temp path.

## Determinism

- Freeze or avoid `datetime.now()` where it changes results; pass explicit dates.
- Assert on stable content (counts, ids, flags) rather than long prose.
- Use `asyncio.run(...)` for async bot methods; there is no pytest-asyncio plugin.

## Coverage

- Each test should cover a happy path and at least one failure or boundary path (404, malformed cache, offline miss, same-day guard).
- Do not delete or weaken an existing assertion to make a change pass.
- Keep the suite above the CI floor (75%); new features should raise coverage, not lower it.
