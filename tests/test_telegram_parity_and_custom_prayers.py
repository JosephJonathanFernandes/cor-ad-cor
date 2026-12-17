"""Tests for Telegram feature parity and user-authored prayers."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.data_sources import scripture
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
        data_dir=tmp_path / "data",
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


def _message(text: str) -> dict:
    return {"message": {"chat": {"id": 7}, "text": text}}


def test_telegram_parity_commands(tmp_path: Path, monkeypatch) -> None:
    service = _make_service(tmp_path)
    monkeypatch.setattr(
        scripture,
        "_fetch_remote",
        lambda reference, timeout=8.0: {
            "reference": "John 3:16",
            "text": "For God so loved the world.",
            "translation_name": "World English Bible",
            "verses": [],
        },
    )
    bot = TelegramCompanionBot(bot_token="", service=service, offline=False)

    bible = asyncio.run(bot.handle_update(_message("/bible John 3:16")))
    assert bible is not None
    assert "For God so loved the world." in bible.text

    plan = asyncio.run(bot.handle_update(_message("/plan")))
    assert plan is not None
    assert "Catechism in a Year" in plan.text

    stations = asyncio.run(bot.handle_update(_message("/stations")))
    assert stations is not None
    assert "The Way of the Cross" in stations.text
    assert "14. Jesus is laid in the tomb" in stations.text

    hour = asyncio.run(bot.handle_update(_message("/holyhour")))
    assert hour is not None
    assert "Eucharistic Holy Hour" in hour.text

    litany = asyncio.run(bot.handle_update(_message("/litany loreto")))
    assert litany is not None
    assert "Litany of Loreto" in litany.text
    unknown = asyncio.run(bot.handle_update(_message("/litany nope")))
    assert unknown is not None
    assert "Available litanies" in unknown.text

    no_novena = asyncio.run(bot.handle_update(_message("/novena")))
    assert no_novena is not None
    assert "No active novenas" in no_novena.text
    service.journal.add_novena(
        title="Holy Spirit",
        intention="For peace",
        daily_intentions=["For charity"],
    )
    novena = asyncio.run(bot.handle_update(_message("/novena")))
    assert novena is not None
    assert "Holy Spirit" in novena.text
    assert "Day 0/9" in novena.text

    offline_bot = TelegramCompanionBot(bot_token="", service=service, offline=True)
    saints = asyncio.run(offline_bot.handle_update(_message("/saints Assumption")))
    assert saints is not None
    assert "Assumption" in saints.text


def test_custom_prayer_api_and_store(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/prayers/custom",
            json={"title": "My prayer", "text": "Lord, stay with me."},
        )
        assert created.status_code == 200
        prayer_id = created.json()["id"]

        listing = client.get("/api/v1/prayers/custom")
        assert listing.status_code == 200
        assert listing.json()["total"] == 1
        assert listing.json()["prayers"][0]["title"] == "My prayer"

        deleted = client.delete(f"/api/v1/prayers/custom/{prayer_id}")
        assert deleted.status_code == 200
        assert client.delete(f"/api/v1/prayers/custom/{prayer_id}").status_code == 404
        assert client.get("/api/v1/prayers/custom").json()["total"] == 0
