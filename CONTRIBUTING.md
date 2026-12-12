# Contributing to Cor ad Cor

Thank you for helping build a prayerful, grounded Catholic companion. This project values
correctness, pastoral care, and unhurried simplicity over feature churn.

## Getting Started

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
Copy-Item .env.example .env
.venv\Scripts\python run.py
```

No API keys are required for development: the app falls back to Preview Mode and
`local_hash` embeddings.

## Quality Gates

Every change must pass:

```powershell
.venv\Scripts\ruff check .
.venv\Scripts\mypy
.venv\Scripts\pytest --cov=app --cov-report=term-missing
```

CI runs the same commands (`.github/workflows/ci.yml`).

## Guidelines

- **Grounded faith content.** Cite Scripture and the Catechism accurately. Never invent
  magisterial quotes or paragraph numbers.
- **Pastoral care first.** The crisis guardrail in `app/prompts/companion.py` must never be
  weakened or bypassed.
- **Privacy.** Personal reflections stay local (SQLite) unless the user explicitly opts in.
  Never log reflections or secrets.
- **Style.** Match the surrounding code: typed Python, small dataclasses, docstrings on
  public functions, and tests for every behavior change.
- **Frontend.** The PWA is dependency-free vanilla JS. Escape all user-visible text with
  `escapeHtml` before inserting it into the DOM.

## Adding a Feature

1. Add the data source or service logic under `app/`.
2. Expose it through `app/main.py` (sync and, where useful, SSE streaming variants).
3. Add a pytest covering the happy path and one failure mode.
4. Update `README.md` and `CHANGELOG.md`.

## Pastoral Boundary

This project is a prayer companion, not a substitute for professional mental health care,
spiritual direction, or the Sacrament of Penance with a Catholic priest.
