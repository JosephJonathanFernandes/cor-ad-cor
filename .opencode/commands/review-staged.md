---
description: Review the staged diff for bugs, regressions, and missing tests
agent: reviewer
subagent: true
---

Review the currently staged changes.

Staged diff:

!`git diff --cached --stat && git diff --cached`

Report findings in severity order with file and line references. Cover correctness, regressions, privacy/pastoral issues, and missing tests. Do not modify files.
