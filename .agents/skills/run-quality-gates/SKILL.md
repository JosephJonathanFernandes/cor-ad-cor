---
name: run-quality-gates
description: Runs the Cor ad Cor quality gates (ruff, mypy, pytest with coverage, optional JS and DOM-id checks) and reports failures. Use when a change is ready to verify, before committing or pushing, or when CI fails and you need to reproduce it locally. Don't use for deploying or editing code.
---

# Run Quality Gates

## When to use

- After editing Python, frontend, or test files.
- Before `git commit` / `git push`.
- To reproduce a red CI run (`.github/workflows/ci.yml`).

## Commands (from the repository root)

Windows PowerShell (this workspace):

1. `.venv\Scripts\python -m ruff check .`
2. `.venv\Scripts\python -m mypy`
3. `.venv\Scripts\python -m pytest -q --cov=app --cov-report=term`

POSIX / CI:

1. `ruff check .`
2. `mypy`
3. `pytest -q --cov=app --cov-report=term`

Deeper checks (run what the change touches):

4. `.venv\Scripts\python scripts\smoke_api.py` - every API route and write roundtrip on a throwaway database (API changes).
5. `.venv\Scripts\python scripts\check_dom_ids.py` - JS id references vs `index.html` (frontend changes).
6. `node --check app\static\app.js` and `node --check app\static\sw.js` (Node is available locally but is not a project dependency; CI runs these plus `scripts/check_dom_ids.py`).

## Procedure

1. Run lint and types first; they are the fastest signal. Fix them before running tests.
2. If `pytest` fails, reproduce one test alone: `.venv\Scripts\python -m pytest tests/<file>::<test> -q`.
3. Fix the cause, then re-run the full suite; never leave a narrower run as final evidence.
4. Confirm the final summary: test count plus the coverage `TOTAL` line (CI floor is 75%).
5. Report the exact commands run and their outcomes.

## Rules

- Do not commit or push with a failing gate.
- Do not lower the coverage floor or skip tests to get green.
- Tests must not hit the network or the real journal database; if one does, that is the bug to fix.
