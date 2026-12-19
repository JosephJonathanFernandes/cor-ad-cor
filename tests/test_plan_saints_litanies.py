"""Tests for the Catechism-in-a-Year plan, saint search, and litany treasury."""

from __future__ import annotations

import datetime as dt
from itertools import pairwise
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.data_sources.calendar_view import search_liturgical_year
from app.data_sources.litanies import find_litany, get_litanies
from app.llm.router import GroqGeminiRouter
from app.main import create_app
from app.rag.catechism import CatechismIndex, LocalDeterministicEmbeddings
from app.services.ccc_plan import TOTAL_PARAGRAPHS, plan_bounds
from app.services.companion import CompanionService
from app.services.nt_plan import nt_chapter_sequence, nt_plan_bounds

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


# --- Catechism plan ----------------------------------------------------------


def test_plan_bounds_cover_every_paragraph_without_gaps() -> None:
    for days_in_year in (365, 366):
        ranges = [plan_bounds(day, days_in_year) for day in range(1, days_in_year + 1)]
        assert ranges[0][0] == 1
        assert ranges[-1][1] == TOTAL_PARAGRAPHS
        for (_, previous_end), (next_start, _) in pairwise(ranges):
            assert next_start == previous_end + 1
        covered = sum(end - start + 1 for start, end in ranges)
        assert covered == TOTAL_PARAGRAPHS


def test_nt_plan_covers_all_260_chapters() -> None:
    sequence = nt_chapter_sequence()
    assert len(sequence) == 260
    assert sequence[0] == "Matthew 1"
    assert sequence[-1] == "Revelation 22"

    for days_in_year in (365, 366):
        covered: list[int] = []
        for day in range(1, days_in_year + 1):
            start, end = nt_plan_bounds(day, days_in_year, total=260)
            covered.extend(range(start, end))
        assert covered == list(range(260))


def test_nt_plan_api_progress_roundtrip(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        rest_day = client.get("/api/v1/bible/plan", params={"date": "2026-01-01"})
        assert rest_day.status_code == 200
        assert rest_day.json()["chapters"] == []

        day = client.get("/api/v1/bible/plan", params={"date": "2026-12-17"})
        payload = day.json()
        assert payload["total_days"] == 365
        assert payload["total_chapters"] == 260
        assert isinstance(payload["chapters"], list)

        completed = client.put(
            "/api/v1/bible/plan",
            json={"date": "2026-12-17", "completed": True},
        )
        assert completed.status_code == 200
        assert completed.json()["completed"] is True
        assert completed.json()["completed_days"] == 1


def test_ccc_plan_api_progress_roundtrip(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        day = client.get("/api/v1/ccc/plan", params={"date": "2026-12-15"})
        assert day.status_code == 200
        payload = day.json()
        assert payload["day_number"] == 349
        assert payload["total_days"] == 365
        assert payload["start_paragraph"] <= payload["end_paragraph"]
        assert payload["completed"] is False

        completed = client.put(
            "/api/v1/ccc/plan",
            json={"date": "2026-12-15", "completed": True},
        )
        assert completed.status_code == 200
        assert completed.json()["completed"] is True
        assert completed.json()["completed_days"] == 1

        reopened = client.put(
            "/api/v1/ccc/plan",
            json={"date": "2026-12-15", "completed": False},
        )
        assert reopened.json()["completed"] is False
        assert reopened.json()["completed_days"] == 0


# --- Saints search -----------------------------------------------------------


def test_saints_search_matches_fixed_solemnities_offline(tmp_path: Path) -> None:
    results = search_liturgical_year(
        "Assumption",
        year=2026,
        cache_dir=tmp_path / "cache",
        offline=True,
    )
    assert any(item["date"] == "2026-08-15" for item in results)

    all_saints = search_liturgical_year(
        "All Saints",
        year=2026,
        cache_dir=tmp_path / "cache",
        offline=True,
    )
    assert any(item["date"] == "2026-11-01" for item in all_saints)

    assert search_liturgical_year("zzzz", year=2026, cache_dir=tmp_path / "cache", offline=True) == []


# --- Litanies ----------------------------------------------------------------


def test_litany_treasury_content() -> None:
    litanies = get_litanies()
    assert len(litanies) >= 2
    slugs = {litany.slug for litany in litanies}
    assert {"loreto", "humility"} <= slugs

    loreto = find_litany("loreto")
    assert loreto is not None
    assert loreto.response == "pray for us"
    assert len(loreto.invocations) > 40
    assert find_litany("does-not-exist") is None


def test_litany_endpoints(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)
    with TestClient(app) as client:
        listing = client.get("/api/v1/litanies")
        assert listing.status_code == 200
        assert listing.json()["total"] >= 2

        loreto = client.get("/api/v1/litanies/loreto")
        assert loreto.status_code == 200
        assert loreto.json()["title"] == "Litany of Loreto"

        missing = client.get("/api/v1/litanies/nope")
        assert missing.status_code == 404


def test_saints_search_endpoint_offline(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/saints/search",
            params={"q": "Assumption", "year": 2026, "offline": True},
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["year"] == 2026
    assert any(item["date"] == "2026-08-15" for item in payload["results"])


def test_christian_year_dates_are_consistent() -> None:
    # Sanity-check the liturgical anchor used by the plan and obligations.
    from app.data_sources.obligations import easter_sunday

    assert easter_sunday(2026) == dt.date(2026, 4, 5)
