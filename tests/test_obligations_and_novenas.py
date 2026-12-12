"""Tests for days of obligation/fasting and the nine-day novena tracker."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.data_sources.obligations import (
    ash_wednesday,
    easter_sunday,
    good_friday,
    holy_days_of_obligation,
    obligations_for_date,
    obligations_for_month,
)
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


# --- Obligations -------------------------------------------------------------


def test_paschal_dates() -> None:
    assert easter_sunday(2024) == dt.date(2024, 3, 31)
    assert easter_sunday(2025) == dt.date(2025, 4, 20)
    assert easter_sunday(2026) == dt.date(2026, 4, 5)
    assert ash_wednesday(2026) == dt.date(2026, 2, 18)
    assert good_friday(2026) == dt.date(2026, 4, 3)


def test_holy_days_follow_us_norms() -> None:
    days = holy_days_of_obligation(2026)
    assert dt.date(2026, 1, 1) in days  # Mary, Mother of God (Thursday)
    assert dt.date(2026, 8, 15) in days  # Assumption (Saturday)
    assert dt.date(2026, 12, 25) in days
    # Saints Peter and Paul falls on Monday 2026-06-29, so it is not obligatory in the US.
    assert dt.date(2026, 6, 29) not in days


def test_fasting_and_abstinence_flags() -> None:
    ash = obligations_for_date(dt.date(2026, 2, 18))
    assert ash.is_fasting
    assert ash.is_abstinence

    good = obligations_for_date(dt.date(2026, 4, 3))
    assert good.is_fasting
    assert good.is_abstinence

    lenten_friday = obligations_for_date(dt.date(2026, 2, 27))
    assert lenten_friday.is_abstinence
    assert not lenten_friday.is_fasting

    easter_friday = obligations_for_date(dt.date(2026, 5, 8))
    assert not easter_friday.is_abstinence


def test_month_obligations_include_ash_wednesday() -> None:
    items = obligations_for_month(2026, 2)
    assert items["2026-02-18"].is_fasting
    assert any(item.is_abstinence for item in items.values())


# --- Novena store ------------------------------------------------------------


def test_novena_progress_completes_after_nine_days(tmp_path: Path) -> None:
    store = JournalStore(tmp_path / "memory.db")
    novena = store.add_novena(
        title="Holy Spirit",
        intention="For peace",
        prayer="Come, Holy Spirit.",
        daily_intentions=[f"Day {i}" for i in range(1, 10)],
    )
    assert novena.days_completed == 0
    assert novena.total_days == 9

    first = store.pray_novena(novena.id)
    assert first is not None
    assert first.days_completed == 1

    # A second prayer on the same calendar day must not advance the count.
    same_day = store.pray_novena(novena.id)
    assert same_day is not None
    assert same_day.days_completed == 1

    for _ in range(8):
        with store._connection() as conn:
            conn.execute("UPDATE novenas SET last_prayed_on = '' WHERE id = ?", (novena.id,))
            conn.commit()
        updated = store.pray_novena(novena.id)
        assert updated is not None

    assert updated.days_completed == 9
    assert updated.status == "completed"


# --- API ---------------------------------------------------------------------


def test_novena_api_and_calendar_obligations(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        templates = client.get("/api/v1/novenas/templates")
        assert templates.status_code == 200
        payload = templates.json()["templates"]
        assert len(payload) >= 4
        assert all(len(t["daily_intentions"]) == 9 for t in payload)

        created = client.post(
            "/api/v1/novenas",
            json={
                "title": payload[0]["title"],
                "intention": "For my family",
                "prayer": payload[0]["prayer"],
                "daily_intentions": payload[0]["daily_intentions"],
            },
        )
        assert created.status_code == 200
        novena_id = created.json()["id"]

        prayed = client.post(f"/api/v1/novenas/{novena_id}/pray")
        assert prayed.status_code == 200
        assert prayed.json()["days_completed"] == 1

        listed = client.get("/api/v1/novenas")
        assert listed.json()["total"] == 1

        assert client.delete(f"/api/v1/novenas/{novena_id}").status_code == 200
        assert client.delete(f"/api/v1/novenas/{novena_id}").status_code == 404

        calendar = client.get(
            "/api/v1/calendar",
            params={"year": 2026, "month": 2, "offline": True},
        )
        assert calendar.status_code == 200
        ash = next(d for d in calendar.json()["days"] if d["date"] == "2026-02-18")
        assert ash["obligations"]["is_fasting"] is True
        assert calendar.json()["region_note"]
