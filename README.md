# Cor ad Cor — Catholic Daily Liturgical & Spiritual Companion

[![Cor ad Cor CI](https://github.com/JosephJonathanFernandes/cor-ad-cor/actions/workflows/ci.yml/badge.svg)](https://github.com/JosephJonathanFernandes/cor-ad-cor/actions/workflows/ci.yml)

> *"Heart speaks to heart."* — St. John Henry Newman

A local-first, ad-free Catholic companion that brings **today's Mass readings**, the **Saint of the Day**, the **full Catechism (`CCC §1–2865`)**, the **73-book Bible**, and classic devotions into plain, unhurried language — with strict citation verification and private, on-device spiritual journaling.

No API keys are required to start: **Preview Mode** and `local_hash` embeddings work out of the box.

## Architecture

```mermaid
flowchart LR
  subgraph Sources["Grounded Sources (cached)"]
    VN["Vatican News / USCCB / Universalis\nReadings + Words of Popes"]
    CA["CalAPI + Wikipedia\nSeason, Calendar & Saints"]
    BIBLE["bible-api.com\n73-book Catholic Canon"]
    CCC["CCC §1–2865\nFAISS + Hybrid Search"]
  end

  subgraph Core["FastAPI Core (app/)"]
    SVC["CompanionService\n+ Pastoral Crisis Guardrail"]
    VER["Citation Verifier\n& Auto-Hydrator"]
    ROUTER["4-Key Groq Router\n→ Gemini Fallback"]
    STORE["Local SQLite\njournal, bookmarks, intentions,\nnovenas, prayers, plans"]
    DELIVERY["Telegram Bot\n+ Scheduled Reminders + edge-tts"]
  end

  subgraph Client["Installable PWA (app/static/, vanilla JS)"]
    UI["Sanctuary UI\nSSE streaming, offline cache (IndexedDB)"]
  end

  VN --> SVC
  CA --> SVC
  BIBLE --> SVC
  CCC --> SVC
  STORE --> SVC
  SVC --> ROUTER --> VER --> UI
  VER --> DELIVERY
  UI <-->|"GET/POST + SSE"| SVC
```

## What's Included

**Grounded daily prayer**
- Live liturgical readings, Saint of the Day, Words of the Popes, liturgical year, and US holy days / fasting / abstinence badges
- Five companion flows (Daily Briefing, Personal Check-In, Ignatian Examen, Confession Prep, *Lectio Divina*) with SSE streaming, clickable citation pills, and pastoral crisis guardrails
- Full CCC RAG with exact `§` lookup, hybrid FAISS + lexical search, and automatic post-generation citation verification

**Scripture & devotions**
- 73-book Catholic canon, cached passage lookup, verse highlighting, chapter stepping, and a **New Testament in a Year** plan
- **Catechism in a Year** plan, Rosary with mystery sync, Stations of the Cross, Divine Mercy Chaplet, Seven Sorrows Rosary, Eucharistic Holy Hour, litanies, classic prayers with Latin, and a year-round saints search
- Ten Commandments Examination of Conscience, guided five-step Confession walkthrough, and a private confession-list builder

**Private journaling & habits**
- Local SQLite store for reflections, bookmarks, intentions, answered graces, custom prayers, and custom novenas
- Gentle 14-day prayer rhythm, pressure-free streaks and milestones, Daily Prayer Rule checklist, and a gratitude-filled Year in Review
- Unified personal search (`Ctrl+K`), full backup export/import, quote-card PNG export, and a confirmed full data wipe

**Delivery & production**
- Installable PWA with Morning Light / Evening Vigil themes, reduced-motion and text-size settings, offline day pack, and keyboard shortcuts
- Telegram bot with full command parity (`/today`, `/voice`, `/examen`, `/rosary`, `/plan`, `/bible`, `/stations`, `/holyhour`, `/litany`, `/novena`, `/intend`, `/grace`, `/review`), scheduled reminders, and MP3 voice-notes
- Per-IP rate limiting, security headers (CSP, HSTS, nosniff), Docker and Render deployment, and CI quality gates

See [`CHANGELOG.md`](CHANGELOG.md) for the complete version history.

## Quickstart

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Optional: add GROQ_API_KEY_1..4 / GEMINI_API_KEY for live AI; TELEGRAM_BOT_TOKEN for the bot

# Optional: download and index all 2,865 CCC paragraphs (otherwise the starter seed is used)
.venv\Scripts\python scripts\fetch_ccc_full.py

# Start at http://127.0.0.1:8010 (auto-selects the next free port)
.venv\Scripts\python run.py
```

Interactive API docs are served at `/docs`; health at `/health`. POSIX equivalents drop `.venv\Scripts\`.

## Development & Quality Gates

```powershell
.venv\Scripts\python -m ruff check .                              # lint
.venv\Scripts\python -m mypy                                      # type-check
.venv\Scripts\python -m pytest -q --cov=app --cov-report=term     # tests + coverage
.venv\Scripts\python scripts\smoke_api.py                         # 70-check API sweep
.venv\Scripts\python scripts\check_dom_ids.py                     # JS/HTML id consistency
node --check app\static\app.js                                    # frontend syntax
```

CI (`.github/workflows/ci.yml`) runs all of these on every push and pull request (with a 75% coverage floor), plus `python scripts/ingest_ccc.py` to build the starter index. See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`AGENTS.md`](AGENTS.md) for coding rules and agent workflows.

## Project Layout

```text
app/
  main.py / config.py / middleware.py   # FastAPI routes, settings, rate limiting & headers
  data_sources/                         # liturgy, calendar, Scripture, prayers, devotions, litanies
  llm/router.py                         # key rotation, cooldowns, Gemini fallback
  rag/                                  # CCC loader, FAISS index, citation verifier
  memory/journal.py                     # local SQLite store
  services/                             # companion flows, reading plans, rhythm, streaks, review
  delivery/                             # Telegram bot, scheduled reminders, edge-tts
  prompts/                              # system prompts, pastoral crisis guardrail
  static/                               # dependency-free installable PWA
data/                                   # CCC corpus, generated FAISS index, caches, journal DB
scripts/                                # ingestion, Telegram/digest runners, smoke checks
tests/                                  # pytest suite
```

## Deployment

```powershell
docker compose up --build
```

Or deploy the included [`render.yaml`](render.yaml) blueprint. The container honours the host-provided `PORT` (Render, Cloud Run) and defaults to `8000`, with a `/health` healthcheck.

## Privacy & Pastoral Boundary

All personal data stays on your device in local SQLite and IndexedDB. No account, tracking, or subscription; use **Settings → Delete All My Data** to remove everything. See [`SECURITY.md`](SECURITY.md).

*Cor ad Cor* is a prayerful companion grounded in Sacred Scripture and the Catechism of the Catholic Church. It is not a substitute for professional mental health counseling, spiritual direction, or the Sacrament of Penance and Reconciliation with a Catholic priest.

## License

[MIT License](LICENSE). Scripture quotations are from the public-domain World English Bible via [bible-api.com](https://bible-api.com).
