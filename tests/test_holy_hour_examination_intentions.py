"""Tests for the Holy Hour, Examination of Conscience, and Prayer Intentions."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.data_sources.devotions import holy_hour, seven_sorrows_rosary
from app.data_sources.examination import examination_of_conscience
from app.delivery.telegram_bot import TelegramCompanionBot
from app.llm.router import GroqGeminiRouter
from app.main import create_app
from app.memory.journal import JournalStore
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


# --- Holy Hour ---------------------------------------------------------------


def test_holy_hour_content_is_complete() -> None:
    hour = holy_hour()
    assert hour.opening_hymn
    assert len(hour.meditations) == 4
    for meditation in hour.meditations:
        assert meditation.title
        assert meditation.scripture
        assert meditation.reflection
    assert hour.silence_guidance
    assert hour.closing_hymn
    assert hour.benediction_prayer


def test_seven_sorrows_content_is_complete() -> None:
    rosary = seven_sorrows_rosary()
    assert rosary.opening
    assert rosary.decade_prayer
    assert rosary.closing
    assert [sorrow.number for sorrow in rosary.sorrows] == list(range(1, 8))
    for sorrow in rosary.sorrows:
        assert sorrow.title
        assert sorrow.scripture
        assert sorrow.meditation


# --- Examination of Conscience ----------------------------------------------


def test_examination_covers_ten_commandments() -> None:
    examination = examination_of_conscience()
    assert examination.pastoral_note
    assert examination.how_to
    assert [c.number for c in examination.commandments] == list(range(1, 11))
    for commandment in examination.commandments:
        assert commandment.title
        assert len(commandment.questions) >= 4
    assert examination.act_of_contrition
    assert len(examination.confessional_guide) >= 5


# --- Prayer intentions -------------------------------------------------------


def test_intention_store_lifecycle(tmp_path: Path) -> None:
    store = JournalStore(tmp_path / "memory.db")

    created = store.add_intention(text="For my mother's surgery", note="Tuesday")
    assert created.status == "open"
    assert created.id > 0

    listed = store.list_intentions()
    assert [i.id for i in listed] == [created.id]

    answered = store.update_intention(created.id, status="answered")
    assert answered is not None
    assert answered.status == "answered"
    assert answered.answered_at

    reopened = store.update_intention(created.id, status="open")
    assert reopened is not None
    assert reopened.answered_at == ""

    assert store.delete_intention(created.id) is True
    assert store.get_intention(created.id) is None
    assert store.delete_intention(created.id) is False


def test_intention_api_crud(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/intentions",
            json={"text": "For peace in my family", "note": "Dinner together"},
        )
        assert created.status_code == 200
        intention_id = created.json()["id"]

        listed = client.get("/api/v1/intentions")
        assert listed.json()["total"] == 1

        answered = client.patch(
            f"/api/v1/intentions/{intention_id}",
            json={"status": "answered"},
        )
        assert answered.status_code == 200
        assert answered.json()["status"] == "answered"

        filtered = client.get("/api/v1/intentions", params={"status": "answered"})
        assert filtered.json()["total"] == 1

        deleted = client.delete(f"/api/v1/intentions/{intention_id}")
        assert deleted.status_code == 200
        assert client.get("/api/v1/intentions").json()["total"] == 0

        missing = client.patch("/api/v1/intentions/999", json={"status": "answered"})
        assert missing.status_code == 404


def test_devotion_and_examination_endpoints(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        hour = client.get("/api/v1/devotions/holy-hour")
        assert hour.status_code == 200
        assert len(hour.json()["meditations"]) == 4

        examination = client.get("/api/v1/confession/examination")
        assert examination.status_code == 200
        assert len(examination.json()["commandments"]) == 10

        sorrows = client.get("/api/v1/devotions/seven-sorrows")
        assert sorrows.status_code == 200
        assert len(sorrows.json()["sorrows"]) == 7


def test_telegram_intention_commands(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    bot = TelegramCompanionBot(bot_token="test-token", service=service)
    update = {"message": {"chat": {"id": 42}, "text": "/intend For a happy death"}}

    action = asyncio.run(bot.handle_update(update))
    assert action is not None
    assert "Saved intention" in action.text

    listing = asyncio.run(
        bot.handle_update({"message": {"chat": {"id": 42}, "text": "/intentions"}})
    )
    assert listing is not None
    assert "For a happy death" in listing.text
