"""Tests for the day journey (verse, timeline, pack) and full personal data wipe."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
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


def test_verse_timeline_and_offline_pack(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)
    with TestClient(app) as client:
        verse = client.get(
            "/api/v1/day/verse",
            params={"date": "2026-12-30", "offline": True},
        )
        assert verse.status_code == 200
        assert verse.json()["text"]
        assert verse.json()["reference"]

        timeline = client.get(
            "/api/v1/day/timeline",
            params={"date": "2026-12-30", "offline": True},
        )
        assert timeline.status_code == 200
        moments = timeline.json()["moments"]
        assert len(moments) == 6
        assert sum(1 for m in moments if m["is_now"]) == 1

        pack = client.get(
            "/api/v1/day/pack",
            params={"date": "2026-12-30", "offline": True},
        )
        assert pack.status_code == 200
        payload = pack.json()
        assert payload["date"] == "2026-12-30"
        for key in (
            "liturgy",
            "season_guide",
            "ccc_citations",
            "rosary",
            "verse",
            "timeline",
            "calendar",
            "ccc_plan",
            "nt_plan",
        ):
            assert key in payload
        assert payload["liturgy"]["source"] == "offline_sample"


def test_data_summary_and_full_wipe(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    app = create_app(service_override=service, rate_limit_per_minute=0)

    with TestClient(app) as client:
        client.post("/api/v1/intentions", json={"text": "For peace"}).raise_for_status()
        client.post(
            "/api/v1/bookmarks",
            json={
                "liturgical_date": "2026-12-30",
                "category": "daily",
                "title": "A bookmark",
                "content": "Saved reflection.",
            },
        ).raise_for_status()
        client.post(
            "/api/v1/prayer-journal",
            json={"title": "A grace", "text": "A quiet answer."},
        ).raise_for_status()
        client.put(
            "/api/v1/prayer-rule",
            json={"date": "2026-12-30", "practice": "Morning offering", "completed": True},
        ).raise_for_status()
        client.put(
            "/api/v1/ccc/plan",
            json={"date": "2026-12-30", "completed": True},
        ).raise_for_status()

        summary = client.get("/api/v1/data/summary").json()
        assert summary["storage"] == "local SQLite"
        assert summary["counts"]["intentions"] == 1
        assert summary["counts"]["bookmarks"] == 1
        assert summary["counts"]["prayer_journal"] == 1
        assert summary["counts"]["reading_plan_days"] == 1
        assert summary["counts"]["prayer_rule_days"] == 1
        assert summary["total"] >= 5

        wiped = client.delete("/api/v1/data")
        assert wiped.status_code == 200
        assert client.get("/api/v1/data/summary").json()["total"] == 0
        assert client.get("/api/v1/intentions").json()["total"] == 0
        assert client.get("/api/v1/streaks").json()["current_streak"] == 0
