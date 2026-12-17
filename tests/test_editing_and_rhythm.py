"""Tests for journal editing and the gentle prayer-rhythm view."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.llm.router import GroqGeminiRouter
from app.main import create_app
from app.memory.journal import JournalStore
from app.rag.catechism import CatechismIndex, LocalDeterministicEmbeddings
from app.services.ccc_plan import PLAN_NAME
from app.services.companion import CompanionService
from app.services.rhythm import build_prayer_rhythm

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


def test_update_entry_retags_themes(tmp_path: Path) -> None:
    store = JournalStore(tmp_path / "memory.db")
    entry = store.add_entry(
        liturgical_date="2026-12-17",
        season="Advent",
        entry_type="checkin",
        user_note="Anxious about work",
    )
    assert "anxiety, fear & uncertainty" in entry.themes

    updated = store.update_entry(entry.id, user_note="Grateful for rest")
    assert updated is not None
    assert updated.user_note == "Grateful for rest"
    assert "gratitude, peace & consolation" in updated.themes

    assert store.update_entry(9999, user_note="x") is None


def test_rhythm_collects_journal_plan_novena_and_intention(tmp_path: Path) -> None:
    store = JournalStore(tmp_path / "memory.db")
    today = dt.date.today()

    store.add_entry(
        liturgical_date=today.isoformat(),
        season="Advent",
        entry_type="checkin",
        user_note="A note today",
    )
    store.set_plan_day(PLAN_NAME, (today - dt.timedelta(days=1)).isoformat(), True)

    novena = store.add_novena(title="Holy Spirit", daily_intentions=["Charity"])
    with store._connection() as conn:
        conn.execute(
            "UPDATE novenas SET last_prayed_on = ? WHERE id = ?",
            ((today - dt.timedelta(days=2)).isoformat(), novena.id),
        )
        conn.commit()

    intention = store.add_intention(text="For peace")
    store.update_intention(intention.id, status="answered")

    rhythm = build_prayer_rhythm(store, days=14, today=today)

    assert rhythm.window_days == 14
    assert len(rhythm.days) == 14
    active = {day.date: day.sources for day in rhythm.days if day.active}
    assert active[today.isoformat()] == ("intention", "journal")
    assert active[(today - dt.timedelta(days=1)).isoformat()] == ("catechism",)
    assert active[(today - dt.timedelta(days=2)).isoformat()] == ("novena",)
    assert rhythm.active_days == 3


def test_memory_patch_and_rhythm_endpoints(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    entry = service.journal.add_entry(
        liturgical_date="2026-12-17",
        season="Advent",
        entry_type="checkin",
        user_note="Original note",
    )
    app = create_app(service_override=service, rate_limit_per_minute=0)

    with TestClient(app) as client:
        patched = client.patch(
            f"/api/v1/memory/{entry.id}",
            json={"user_note": "Edited note"},
        )
        assert patched.status_code == 200
        assert patched.json()["user_note"] == "Edited note"

        missing = client.patch("/api/v1/memory/9999", json={"user_note": "x"})
        assert missing.status_code == 404

        rhythm = client.get("/api/v1/rhythm")
        assert rhythm.status_code == 200
        assert len(rhythm.json()["days"]) == 14
