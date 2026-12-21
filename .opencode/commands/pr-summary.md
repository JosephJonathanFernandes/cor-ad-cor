---
description: Draft a pull request title and description from this branch's diff
---

Branch changes from `origin/main`:

!`git log --oneline origin/main..HEAD && git diff --stat origin/main...HEAD`

Write a concise pull request title and description covering:

- What changed and why
- User-visible behavior
- Tests and verification performed
- Risks or follow-ups

Base it strictly on the diff above; do not invent changes. If `origin/main` is unavailable, say so and use the merge-base with `main` instead.
