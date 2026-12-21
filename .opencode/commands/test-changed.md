---
description: Run the project quality gates for the current changes
---

Changed files:

!`git status --short`

Run the quality gates from the repository root (Windows PowerShell):

1. `.venv\Scripts\python -m ruff check .`
2. `.venv\Scripts\python -m mypy`
3. `.venv\Scripts\python -m pytest -q --cov=app --cov-report=term`

On non-Windows, drop `.venv\Scripts\` (use `python -m ...`). If only frontend files changed, also run `node --check app\static\app.js`.

Summarize pass/fail per gate with the exact failing output. Do not fix unrelated pre-existing failures.
