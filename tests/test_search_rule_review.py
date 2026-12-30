"""Tests for unified search, the daily prayer rule, and the annual review."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.delivery.telegram_bot import TelegramCompanionBot
from app.llm.router import GroqGeminiRouter
from app.main import create_app
from app.rag.catechism import CatechismIndex, LocalDeterministicEmbeddings
from app.services.companion import CompanionService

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


def test_unified_search_across_kinds(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    service.journal.add_entry(
        liturgical_date="2026-12-29",
        season="Advent",
        entry_type="checkin",
        user_note="A quiet moment of peace today",
    )
    service.journal.add_bookmark(
        liturgical_date="2026-12-29",
        category="daily",
        title="Peace in Advent",
        content="Wait in peace",
    )
    service.journal.add_intention(text="For peace in my family")
    service.journal.add_prayer_entry(title="Peace returned", text="A calm afternoon.")
    service.journal.add_custom_prayer(title="Prayer for peace", text="Lord, give peace.")

    app = create_app(service_override=service, rate_limit_per_minute=0)
    with TestClient(app) as client:
        found = client.get("/api/v1/search", params={"q": "peace"})
        assert found.status_code == 200
        payload = found.json()
        assert payload["total"] >= 5
        kinds = {item["kind"] for item in payload["results"]}
        assert {"reflection", "bookmark", "intention", "grace", "custom_prayer"} <= kinds

        empty = client.get("/api/v1/search", params={"q": "x"})
        assert empty.status_code == 422


def test_prayer_rule_customization_and_progress(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        default = client.get("/api/v1/prayer-rule").json()
        assert len(default["practices"]) == 5
        assert default["done"] == 0

        updated = client.put(
            "/api/v1/prayer-rule",
            json={"date": "2026-12-29", "practice": "Morning offering", "completed": True},
        )
        assert updated.status_code == 200
        assert updated.json()["completed"] == ["Morning offering"]

        custom = client.put(
            "/api/v1/prayer-rule",
            json={"practices": ["Lauds", "Rosary", "Examen"]},
        )
        assert custom.status_code == 200
        assert custom.json()["practices"] == ["Lauds", "Rosary", "Examen"]

        unchecked = client.put(
            "/api/v1/prayer-rule",
            json={"date": "2026-12-29", "practice": "Morning offering", "completed": False},
        )
        assert unchecked.json()["done"] == 0


def test_annual_review_and_telegram_command(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    store = service.journal
    store.add_entry(
        liturgical_date="2026-12-29",
        season="Advent",
        entry_type="checkin",
        user_note="Grateful for quiet and peace",
    )
    store.add_prayer_entry(title="A grace", text="An answer to prayer.", is_answered=True)
    store.add_intention(text="For healing")
    store.update_intention(store.list_intentions()[0].id, status="answered")
    store.add_novena(title="Holy Spirit", days_completed=9, started_on="2026-01-01")

    app = create_app(service_override=service, rate_limit_per_minute=0)
    with TestClient(app) as client:
        review = client.get("/api/v1/review", params={"year": 2026})
        assert review.status_code == 200
        payload = review.json()
        assert payload["reflections"] == 1
        assert payload["graces"] == 1
        assert payload["answered_intentions"] == 1
        assert payload["novenas_completed"] == 1
        assert any(t["theme"] == "gratitude, peace & consolation" for t in payload["top_themes"])

    bot = TelegramCompanionBot(bot_token="", service=service)
    action = asyncio.run(
        bot.handle_update({"message": {"chat": {"id": 5}, "text": "/review"}})
    )
    assert action is not None
    assert "in Review" in action.text
    assert "graces recorded" in action.text


def test_annual_review_handles_empty_year(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    report = __import__(
        "app.services.review", fromlist=["build_annual_review"]
    ).build_annual_review(service.journal, 2020)
    assert report["reflections"] == 0
    assert report["active_days"] == 0
    assert report["top_themes"] == []
