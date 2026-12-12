# Changelog

All notable changes to Cor ad Cor are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.6.0] - 2026-12-10

### Added

- **Sacred Scripture lookup**: `GET /api/v1/bible/books` (the 73-book Catholic canon) and
  `GET /api/v1/bible/passage` with local disk caching for offline prayer, plus a Bible
  lookup card in the Readings tab.
- **New devotions**: Stations of the Cross and the Divine Mercy Chaplet
  (`/api/v1/devotions/stations`, `/api/v1/devotions/divine-mercy`) rendered in the
  renamed Devotions tab.
- **Bookmark backup**: export/import endpoints and UI controls for the saved-reflection
  treasury, matching the existing journal backup.
- **Individual journal entry deletion**: `DELETE /api/v1/memory/{entry_id}` with a
  "Forget" control on each saved entry.
- **`X-RateLimit-Limit` / `X-RateLimit-Remaining`** response headers on rate-limited routes.
- `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `.editorconfig`, and a
  pre-commit configuration.
- Health endpoint now reports the application version.

### Changed

- The Dockerfile honors the host-provided `PORT` (Render, Cloud Run) and defines a
  `HEALTHCHECK`; the PWA manifest gained an explicit `id`/`scope` and the page gained
  Apple/OpenGraph metadata.
- The service worker falls back to the app shell for offline navigations.
- CI now runs lint, type-checking, and coverage-gated tests.

### Fixed

- Streamed LLM chunks no longer lose surrounding whitespace, which previously glued
  words together (`"part one" + "part two"` → `"part onepart two"`).
- A CCC index built with a different embedding provider is now detected and rebuilt
  instead of failing with an opaque FAISS dimension error.
- SQLite journal connections are always closed (no more leaked handles).
- Rate-limiter memory is pruned instead of growing without bound.
- Unexpected streaming failures now emit a clean SSE `error` event and always close
  the source generator.
- Reading caches are written atomically; corrupt journal JSON no longer breaks listing;
  the Telegram webhook secret is compared in constant time.
