# Changelog

All notable changes to Cor ad Cor are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.20.0] - 2026-12-30

### Added

- **Verse of the Day** (`GET /api/v1/day/verse`) drawn from today's Gospel (or a CCC
  anchor) with copy and quote-card actions.
- **Daily Spiritual Timeline** (`GET /api/v1/day/timeline`): six gentle prayer moments
  with the current and next moment marked.
- **One-click Offline Day Pack** (`GET /api/v1/day/pack`) plus a "Save Today" button
  that warms every needed API response in IndexedDB.
- **Full personal data wipe** (`DELETE /api/v1/data`) and a local data summary
  (`GET /api/v1/data/summary`) with a confirmed "Delete All My Data" control.

## [0.19.0] - 2026-12-30

### Added

- **Unified personal search** (`GET /api/v1/search?q=`): one search across reflections,
  bookmarks, intentions, novenas, graces, and custom prayers, with a `Ctrl+K` search dialog.
- **Daily Prayer Rule** (`GET/PUT /api/v1/prayer-rule`): a customizable checklist of up
  to eight practices with per-day progress that feeds the rhythm and streak views.
- **Year in Review** (`GET /api/v1/review`, Telegram `/review`): a gratitude-filled annual
  summary of prayer days, milestones, recurring themes, graces, and answered intentions.

## [0.18.0] - 2026-12-24

### Added

- **Gentle devotional streaks & milestones** (`GET /api/v1/streaks`): current/longest
  streaks and five milestones (3, 7, 30, 100, 365 days) alongside the rhythm strip,
  wording that never shames an unfinished day.
- **Prayer Journal** (`GET/POST/DELETE /api/v1/prayer-journal`): record graces and
  answered prayers, included in the rhythm and full backup restore.
- **Telegram `/grace` and `/graces`** commands for quick grace notes.
- Full backup now also covers prayer-journal entries and custom prayers.

## [0.17.0] - 2026-12-22

### Added

- **Confession-list builder**: checked Examination of Conscience questions become an
  editable private draft with one-click copy and clear.
- **Rosary mystery sync**: "Pray This Decade" jumps the bead tracker to a chosen mystery,
  and the guided prayer now shows the mystery's Scripture and fruit.
- **TTS voice picker** in Settings (applied to MP3 voice-notes), **Bible chapter stepping**
  (previous/next), and **offline-cache inspection/clearing**.

## [0.16.0] - 2026-12-22

### Added

- **Seven Sorrows Rosary** (`GET /api/v1/devotions/seven-sorrows`) with Scripture,
  meditations, and opening/closing prayers, rendered in the Devotions tab.
- **Today at a Glance** dashboard with jump chips for the liturgy, obligations, Rosary,
  both year plans, active novena, intentions, and prayer rhythm.
- **Persisted state**: Examination of Conscience checkboxes (per date) and the
  contemplation timer preset/remaining time now survive reloads.
- The active novena's day and focus are included in the morning Telegram digest.

## [0.15.0] - 2026-12-19

### Added

- **New Testament in a Year**: `GET/PUT /api/v1/bible/plan` spreads all 260 NT chapters
  across the year (with rest days), tracks progress locally, and links each day's chapters
  straight into the Bible reader.
- **Keyboard shortcuts help dialog** (`?`), plus `[` / `]` shortcuts for switching source tabs.
- **Prayer treasury filter** for quickly narrowing the prayer list.
- **Saint of the Day** is now included in the morning Telegram digest.

## [0.14.0] - 2026-12-17

### Added

- **Full backup restore**: `POST /api/v1/data/import` merges an exported backup
  (journal, bookmarks, intentions, novenas) without duplicating existing items, with a
  "Restore Backup" control in the UI.
- **Per-verse saving**: individual Bible verses can be sent to the bookmark treasury.
- **Guided Confession walkthrough**: a five-step flow (Prepare, Examine, Be Sorry,
  Confess, Give Thanks) in the Confession tab.
- **Quote-card images**: reflections can be exported as a 1080×1080 PNG for sharing.

## [0.13.0] - 2026-12-17

### Added

- **Journal editing**: saved reflections can be edited inline (`PATCH /api/v1/memory/{id}`),
  and themes are re-tagged after each edit.
- **Readings audio & copy**: MP3 voice-note and clipboard buttons for the day's Mass readings.
- **Custom novenas**: start your own nine-day novena with a custom title and prayer, not only
  the curated templates.
- **Gentle prayer rhythm** (`GET /api/v1/rhythm`): a pressure-free 14-day strip showing days
  with journal, Catechism-plan, novena, or answered-intention activity.

## [0.12.0] - 2026-12-16

### Added

- **Telegram feature parity**: `/bible`, `/plan`, `/stations`, `/holyhour`, `/saints`,
  `/litany`, and `/novena` bring the web app's content to the bot.
- **Custom prayers**: save your own prayers locally (`GET/POST/DELETE /api/v1/prayers/custom`)
  with a form in the prayer treasury.
- **MP3 voice-notes for any prayer and the current Rosary prayer**, alongside spoken playback.

## [0.11.0] - 2026-12-16

### Added

- **Verse-level Scripture**: bible-api verses are preserved in the passage response and
  cache, rendered as numbered verses, and can be highlighted with the highlight
  persisted in local storage.
- **Guided Rosary completion**: the current decade's mystery is announced, the closing
  Hail Holy Queen appears after the fifth decade, and the current prayer can be spoken.
- **Listen buttons for every prayer** in the treasury using browser speech synthesis.
- **Scheduled Telegram prayer reminders** (`REMINDER_MORNING_TIME` / `REMINDER_EVENING_TIME`)
  running as a background task: intention-aware morning and evening messages, with a
  status row in Settings and config support in `render.yaml`.

## [0.10.0] - 2026-12-15

### Added

- **Catechism in a Year**: `GET/PUT /api/v1/ccc/plan` splits all 2,865 CCC paragraphs
  into one contiguous range per day, with per-year progress stored locally and a
  progress card in the Catechism tab.
- **Saints & Feasts search**: `GET /api/v1/saints/search` scans all twelve months of
  cached liturgical calendar data for a name, with a search box in the Calendar tab.
- **Litany treasury**: `GET /api/v1/litanies` and `/api/v1/litanies/{slug}` with the
  Litany of Loreto and the Litany of Humility, rendered in the Devotions tab.
- Scripture passages can now be saved directly to the bookmark treasury from the
  Bible lookup card.

## [0.9.0] - 2026-12-12

### Added

- **UI/UX overhaul**: a Settings panel with persisted theme, text-size scaling, reduced
  motion, and a PWA install prompt; toast notifications instead of blocking `alert()`
  dialogs; keyboard-navigable tabs with roving focus; visible focus rings; a dedicated
  mobile layout; and PWA app shortcuts.
- **Guided Rosary**: the bead tracker now displays the prayer for the current bead
  (Our Father, Hail Mary, Glory Be & Fatima) and remembers your place.
- **Bible chapter browser**: pick any of the 73 books and a chapter to read, and common
  book abbreviations (`Jn`, `1 Cor`, `Ps`, `Tob`...) now expand automatically.
- **Expanded prayer treasury with Latin**: core prayers (Our Father, Hail Mary, Glory Be,
  Apostles' Creed, Salve Regina, Guardian Angel, grace before/after meals, St. Michael)
  plus a Latin/English toggle in the UI.
- **Search across saved reflections and bookmarks**, and a one-click full local backup
  (`GET /api/v1/data/export`) covering journal, bookmarks, intentions, and novenas.
- `robots.txt` and a version bump surfaced in `/health`.

### Fixed

- WCAG AA contrast for primary buttons in the dark theme, and an accessible-name
  mismatch on the theme toggle. Lighthouse is now 100/100/100 (accessibility,
  best practices, SEO).

## [0.8.0] - 2026-12-12

### Added

- **Days of obligation, fasting, and abstinence** (US norms) computed from the
  Easter computus and exposed in the calendar API plus Holy Day / Fast / Abstain
  badges in the UI, with a diocese disclaimer.
- **Month navigation** for the Saints & Feasts calendar (previous, next, this month).
- **Real offline caching**: successful GET API responses are stored in IndexedDB and
  served when the network is unavailable, with an "Offline • cached" badge. Covers
  readings, rosary, calendar, prayers, devotions, the Examination, and Scripture lookups.
- **Nine-day Novena Tracker**: four curated templates (Divine Mercy, Holy Spirit,
  Our Lady Undoer of Knots, Saint Michael), once-per-day progress, completion state,
  and `GET/POST/DELETE /api/v1/novenas` endpoints with a Devotions-tab card.

## [0.7.0] - 2026-12-12

### Added

- **Eucharistic Holy Hour** (`GET /api/v1/devotions/holy-hour`): opening and closing
  hymns (O Salutaris Hostia, Tantum Ergo), an exposition prayer, four guided meditations,
  silence guidance, and a benediction prayer, rendered in the Devotions tab.
- **Examination of Conscience** (`GET /api/v1/confession/examination`): Ten Commandments
  questions with a non-scrupulous pastoral note, the Act of Contrition, and a
  step-by-step guide for what to say in the confessional.
- **Prayer Intentions**: a new local `prayer_intentions` table with
  `GET/POST/PATCH/DELETE /api/v1/intentions`, a Devotions-tab card, Telegram commands
  (`/intend`, `/intentions`), and open intentions appended to the morning digest.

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
