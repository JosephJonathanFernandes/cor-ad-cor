# Cor ad Cor — Catholic Daily Liturgical & Spiritual Companion

[![Cor ad Cor CI](https://github.com/JosephJonathanFernandes/cor-ad-cor/actions/workflows/ci.yml/badge.svg)](https://github.com/JosephJonathanFernandes/cor-ad-cor/actions/workflows/ci.yml)

> *"Heart speaks to heart."* — St. John Henry Newman

**Cor ad Cor** is a grounded Catholic daily liturgical and spiritual companion that brings **today's Mass readings**, the **Saint of the Day**, **The Words of the Popes**, the **Rosary of the Day**, and the **full 2,865-paragraph Catechism of the Catholic Church (`CCC §1–2865`)** into plain, unhurried human language—delivered in a warm, reflective spiritual-companion voice with strict citation verification.

## Architecture

```mermaid
flowchart LR
  subgraph Sources["Live Catholic Sources (Cached)"]
    VN["Vatican News\n(Readings + Words of Popes)"]
    LA["Lectionary Citations\n+ bible-api.com (Psalm/2nd)"]
    CA["CalAPI + Wikipedia\n(Season & Saint Bio)"]
    CCC["Full CCC §1–2865\n(FAISS + Hybrid Search)"]
  end

  subgraph Core["Cor ad Cor Core Engine (FastAPI)"]
    SVC["CompanionService\n+ Pastoral Crisis Guardrail"]
    VER["Citation Verifier\n& Auto-Hydrator"]
    MEM["Opt-In Local SQLite\nSeason Memory"]
    LLM["4-Key Groq Router\n→ Gemini Fallback"]
  end

  subgraph Channels["Delivery Channels"]
    UI["Installable PWA Web UI\n(SSE Stream + Contemplation Timer)"]
    TTS["Spoken Voice-Notes\n(Web Speech + edge-tts MP3)"]
    TG["Telegram Companion Bot\n(/today /voice /examen /rosary)"]
  end

  VN --> SVC
  LA --> SVC
  CA --> SVC
  CCC --> SVC
  MEM --> SVC
  SVC --> LLM --> VER
  VER --> UI
  VER --> TTS
  VER --> TG
```

## Features Across All Phases

- **Phase 1 — Grounded Core Engine:**
  - **4-Key Groq Rotation + Gemini Fallback** (`app/llm/router.py`) with per-key rate-limit cooldowns.
  - **Full Catechism (`CCC §1–2865`) RAG** (`app/rag/catechism.py`, `scripts/fetch_ccc_full.py`) with exact `CCC §` lookup, hybrid FAISS + lexical search, and automatic post-generation **Citation Verification & Auto-Hydration** (`app/rag/verifier.py`).
  - **Live Liturgical Pipeline** (`app/data_sources/liturgy.py`): Vatican News Word of the Day (Readings + *The Words of the Popes*), Lectionary Citations API + `bible-api.com` full Psalm/Second Reading hydration, CalAPI liturgical season/color, and cached Wikipedia Saint biographies.
- **Phase 2 — "Bring Your Day to Today's Mass" Web App (PWA):**
  - Calm, ad-free "Liturgical Sanctuary" interface with **Morning Light / Evening Vigil** themes, SSE token streaming (`/api/v1/daily/stream`), interactive clickable `[CCC §N]` and `[Gospel]` citation pills, and zero-key **Instant Preview** mode.
- **Phase 3 — Evening Ignatian Examen, Season Memory & Confession Prep:**
  - **3-Minute Nightly Ignatian Examen** (`POST /api/v1/examen`), opt-in local SQLite season theme continuity (`GET /api/v1/memory`, `GET /api/v1/memory/export`, `DELETE /api/v1/memory`), and a **Gentle, Non-Scrupulous Confession Prep Helper** (`POST /api/v1/confession-prep`) with 1-click Copy & Pocket Print layout.
- **Phase 4 & Enhancements — Audio, Telegram, Lectio Divina & Rosary:**
  - **Guided 4-Step *Lectio Divina*** (`POST /api/v1/lectio`) with a **1 / 3 / 5-minute Quiet Contemplation Timer** and gentle bell chime.
  - **Daily Rosary Mysteries** (`GET /api/v1/rosary`, Telegram `/rosary`) with Scripture, Fruits, and `CCC §` anchors.
  - **Spoken Voice-Notes** (`POST /api/v1/audio/voice-note` via `edge-tts`) + **Telegram Bot** (`scripts/run_telegram_bot.py` & `POST /api/v1/telegram/webhook`) + **Scheduled Digest** (`scripts/send_daily_digest.py`).
  - **Production Ready:** Per-IP rate limiting & security headers (`app/middleware.py`), `Dockerfile`, `docker-compose.yml`, `render.yaml`, and GitHub Actions CI.
- **0.6.0 — Scripture, Devotions & Backups:**
  - **Bible Passage Lookup** (`GET /api/v1/bible/passage`) across the **73-book Catholic canon** (`GET /api/v1/bible/books`), cached locally for offline prayer.
  - **Stations of the Cross** and the **Divine Mercy Chaplet** (`GET /api/v1/devotions/stations`, `GET /api/v1/devotions/divine-mercy`) with original meditations and traditional prayers.
  - Individual journal entry deletion, bookmark export/import, and per-route `X-RateLimit-*` headers.
- **0.7.0 — Adoration, Confession & Intentions:**
  - **Eucharistic Holy Hour** (`GET /api/v1/devotions/holy-hour`) with adoration hymns and four guided meditations.
  - **Ten Commandments Examination of Conscience** (`GET /api/v1/confession/examination`) with a non-scrupulous pastoral note, Act of Contrition, and a step-by-step confessional guide.
  - **Prayer Intentions** (`/api/v1/intentions`) kept locally, available in the Telegram bot (`/intend`, `/intentions`) and the morning digest.
- **0.8.0 — Calendar, Offline & Novenas:**
  - **Days of obligation, fasting & abstinence** (US norms) with calendar badges, plus **month navigation** through the Saints & Feasts browser.
  - **True offline mode:** GET API responses are cached in IndexedDB and served when the network drops, with an offline indicator.
  - **Nine-day Novena Tracker** with four curated templates, once-per-day progress, and completion state (`/api/v1/novenas`).
- **0.9.0 — UI/UX & Depth:**
  - **Settings & accessibility:** persisted theme, text-size scaling, reduced motion, install prompt, keyboard-navigable tabs, toasts, mobile layout, and PWA shortcuts.
  - **Guided Rosary** prayer text with remembered bead progress, a **Bible chapter browser** with book abbreviations, and an **expanded prayer treasury with Latin/English toggle**.
  - **Searchable journal/bookmarks** and a one-click **full local backup** (`/api/v1/data/export`). Lighthouse: 100 accessibility, 100 best practices, 100 SEO.
- **0.10.0 — Reading Plan & Search:**
  - **Catechism in a Year** reading plan covering all 2,865 paragraphs with local progress tracking (`/api/v1/ccc/plan`).
  - **Saints & Feasts search** across the liturgical year, a **litany treasury** (Loreto, Humility), and one-click saving of Scripture passages to bookmarks.
- **0.11.0 — Habit & Depth:**
  - **Scheduled Telegram reminders** for morning and evening prayer (`REMINDER_MORNING_TIME`, `REMINDER_EVENING_TIME`).
  - **Verse-level Scripture highlighting**, a completed **guided Rosary** (mystery announcements, Hail Holy Queen, spoken prayer), and **Listen buttons for every prayer**.
- **0.12.0 — Parity & Personalization:**
  - **Telegram parity**: `/bible`, `/plan`, `/stations`, `/holyhour`, `/saints`, `/litany`, and `/novena` commands.
  - **Custom prayers** saved locally, and **MP3 voice-notes** for any prayer or the current Rosary prayer.
- **0.13.0 — Editing & Rhythm:**
  - Inline **journal editing**, **readings audio/copy**, **custom novenas**, and a gentle **14-day prayer rhythm** strip (`/api/v1/rhythm`).
- **0.14.0 — Restore & Share:**
  - **Full backup restore**, **per-verse saving**, a **five-step guided Confession walkthrough**, and **quote-card PNG export** for reflections.
- **0.15.0 — The Word & The Interface:**
  - **New Testament in a Year** reading plan (`/api/v1/bible/plan`) with rest days and local progress.
  - **Keyboard shortcuts help** (`?`), source-tab shortcuts (`[` / `]`), a **prayer filter**, and the **Saint of the Day** in the morning Telegram digest.
- **0.16.0 — Glance & Persistence:**
  - **Today at a Glance** dashboard, the **Seven Sorrows Rosary**, persisted Examination/timer state, and the active novena in the morning digest.
- **0.17.0 — Deeper Existing Features:**
  - **Confession-list builder** from the Examination, **Rosary mystery sync** with guided prayer detail, a **TTS voice picker**, **Bible chapter stepping**, and **offline-cache management**.
- **0.18.0 — Graces & Milestones:**
  - **Prayer Journal** for graces and answered prayers (web + Telegram `/grace`, `/graces`) and **gentle devotional streaks/milestones** (`/api/v1/streaks`).
- **0.19.0 — Search, Rule & Review:**
  - **Unified personal search** (`Ctrl+K`), a customizable **Daily Prayer Rule** checklist, and a gratitude-filled **Year in Review** (`/review` on Telegram).
- **0.20.0 — Today's Journey & Privacy:**
  - **Verse of the Day**, a six-moment **Daily Spiritual Timeline**, a one-click **Offline Day Pack**, and a confirmed **full personal data wipe** with a local data summary.

## Quickstart

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env
# Add GROQ_API_KEY_1..4, GEMINI_API_KEY, and optional TELEGRAM_BOT_TOKEN in .env

# Download, normalize, and FAISS-index all 2,865 Catechism paragraphs (CCC §1–§2865)
.venv\Scripts\python scripts\fetch_ccc_full.py

# Start the Web App & API server (auto-selects a free port starting at 8010)
.venv\Scripts\python run.py

# Run the test suite or live liturgical smoke test
.venv\Scripts\pytest -v
.venv\Scripts\python scripts\smoke_live.py
```

## Development & Quality Gates

```powershell
.venv\Scripts\pip install -r requirements-dev.txt

.venv\Scripts\ruff check .                               # lint
.venv\Scripts\mypy                                       # type-check the app package
.venv\Scripts\pytest --cov=app --cov-report=term-missing # tests + coverage
```

CI (`.github/workflows/ci.yml`) runs lint, type-check, and the test suite with a coverage floor on every push and pull request.

## Project Layout

```text
app/
  config.py             # env-driven settings
  main.py               # FastAPI app factory & routes
  middleware.py         # per-IP rate limiting + security headers
  data_sources/         # liturgy, calendar, hours, rosary, prayers, seasons
  delivery/             # Telegram bot + edge-tts voice notes
  llm/router.py         # 4-key Groq rotation with Gemini fallback
  memory/journal.py     # opt-in local SQLite journal & bookmarks
  rag/                  # CCC loader, FAISS index, citation verifier
  services/companion.py # orchestration service
  static/               # installable PWA (HTML/CSS/JS + service worker)
data/                   # CCC corpus, generated FAISS index, caches, journal
scripts/                # data ingestion, Telegram runner, digest, smoke test
tests/                  # pytest suite
```

## Docker / Cloud Deployment

```powershell
docker compose up --build
```
Or deploy directly via the included [`render.yaml`](render.yaml) blueprint. The container listens on `PORT` when the host provides one (Render, Cloud Run), defaulting to `8000`.

> **Pastoral Boundary:** *Cor ad Cor* is a prayerful companion grounded in Sacred Scripture and the Catechism of the Catholic Church. It is not a substitute for professional mental health counseling, spiritual direction, or the Sacrament of Penance and Reconciliation with a Catholic priest.

## License

Released under the [MIT License](LICENSE). Scripture quotations are from the public-domain World English Bible via [bible-api.com](https://bible-api.com).
