"""Tests for devotional streaks/milestones and the prayer journal."""

from __future__ import annotations

import asyncio
import datetime as dt
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.delivery.telegram_bot import TelegramCompanionBot
from app.llm.router import GroqGeminiRouter
from app.main import create_app
from app.memory.journal import JournalStore
from app.rag.catechism import CatechismIndex, LocalDeterministicEmbeddings
from app.services.ccc_plan import PLAN_NAME
from app.services.companion import CompanionService
from app.services.streaks import build_streak_status

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "ccc" / "ccc_seed.json"


def _make_service(tmp_path: Path) -> CompanionService:
    settings = Settings(
        ccc_seed_path=SEED_PATH,
        ccc_index_dir=tmp_path / "idx",
        readings_cache_dir=tmp_path / "cache",
        scripture_cache_dir=tmp_path / "scripture",
        journal_db_path=tmp_path / "journal" / "memory.db",
    )
    ccc_index = CatechismIndex.load_or_build(
        index_dir=settings.ccc_index_dir,
        source_path=SEED_PATH,
        embeddings=LocalDeterministicEmbeddings(),
    )
    return CompanionService(
        settings=settings,
        router=GroqGeminiRouter(groq_keys=[], gemini_api_key=""),
        ccc_index=ccc_index,
    )


def test_streak_counts_and_milestones(tmp_path: Path) -> None:
    store = JournalStore(tmp_path / "memory.db")
    today = dt.date.today()

    empty = build_streak_status(store, today=today)
    assert empty.current_streak == 0
    assert empty.longest_streak == 0
    assert empty.next_milestone == 3
    assert all(not m["reached"] for m in empty.milestones)

    for offset in range(3):
        store.set_plan_day(
            PLAN_NAME,
            (today - dt.timedelta(days=offset)).isoformat(),
            True,
        )
    three = build_streak_status(store, today=today)
    assert three.current_streak == 3
    assert three.longest_streak == 3
    assert three.milestones[0]["reached"] is True
    assert three.next_milestone == 7

    # Yesterday's streak stays counted when today is not yet prayed.
    store.set_plan_day(PLAN_NAME, today.isoformat(), False)
    still_open = build_streak_status(store, today=today)
    assert still_open.current_streak == 2
    assert still_open.longest_streak == 3


def test_prayer_journal_store_and_api(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    app = create_app(service_override=service, rate_limit_per_minute=0)

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/prayer-journal",
            json={"title": "Clear test", "text": "The results came back clear.", "is_answered": True},
        )
        assert created.status_code == 200
        entry_id = created.json()["id"]
        assert created.json()["is_answered"] is True

        listed = client.get("/api/v1/prayer-journal")
        assert listed.json()["total"] == 1

        filtered = client.get("/api/v1/prayer-journal", params={"category": "gratitude"})
        assert filtered.json()["total"] == 1

        streak = client.get("/api/v1/streaks")
        assert streak.status_code == 200
        assert streak.json()["current_streak"] == 1
        assert streak.json()["longest_streak"] == 1

        assert client.delete(f"/api/v1/prayer-journal/{entry_id}").status_code == 200
        assert client.delete(f"/api/v1/prayer-journal/{entry_id}").status_code == 404


def test_prayer_journal_included_in_full_backup(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    service.journal.add_prayer_entry(title="A grace", text="A quiet answer.")
    app = create_app(service_override=service, rate_limit_per_minute=0)

    with TestClient(app) as client:
        payload = client.get("/api/v1/data/export").json()
        assert payload["prayer_journal"][0]["title"] == "A grace"
        assert "custom_prayers" in payload

        imported = client.post("/api/v1/data/import", json=payload)
        assert imported.status_code == 200
        assert imported.json()["imported"]["prayer_journal"] == 0


def test_telegram_grace_commands(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    bot = TelegramCompanionBot(bot_token="", service=service)

    usage = asyncio.run(
        bot.handle_update({"message": {"chat": {"id": 9}, "text": "/grace"}})
    )
    assert usage is not None and "Usage:" in usage.text

    saved = asyncio.run(
        bot.handle_update(
            {
                "message": {
                    "chat": {"id": 9},
                    "text": "/grace Clear scan | The test came back clear",
                }
            }
        )
    )
    assert saved is not None and "Recorded grace" in saved.text

    listed = asyncio.run(
        bot.handle_update({"message": {"chat": {"id": 9}, "text": "/graces"}})
    )
    assert listed is not None and "Clear scan" in listed.text
