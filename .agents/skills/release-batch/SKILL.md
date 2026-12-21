---
name: release-batch
description: Cuts and publishes a Cor ad Cor release batch (version bump, CHANGELOG, README, gates, commit, push, sync check). Use when the user says push, ship, release, or asks to publish finished work. Don't use to commit unrelated or half-finished changes.
---

# Release a Batch

## 1. Inspect the tree

- `git status --short` and `git diff --stat`.
- Stage only intended work; never include `.env`, `data/journal/`, `data/cache/`, or `data/index/` (they are gitignored, but confirm).

## 2. Version and docs

- Bump `__version__` in `app/__init__.py` (semver: features add a minor).
- Add a `CHANGELOG.md` section at the top with Added/Changed/Fixed bullets.
- Add a matching one-line feature entry to `README.md`.

## 3. Gates

- Run the `run-quality-gates` skill. Do not continue on a failure.

## 4. Commit

```
git add -A
git commit -m "<type>: <summary>" -m "- <detail one>
- <detail two>"
```

Use the repo's conventional style (`feat:`, `fix:`, `chore:`, `docs:`).

## 5. Push and verify

```
git push origin main
git fetch origin --quiet
git status -sb
git log origin/main --oneline -1
```

- The push is successful when the `..<sha> main -> main` line appears and `git status -sb` shows `main...origin/main` without ahead/behind markers.
- On Windows, PowerShell may print git's stderr as `RemoteException` and a nonzero exit code even when the push succeeded; trust the sync check, not the exit code.

## 6. Report

- Commit hash, files changed, and confirmation that `origin/main` matches.
