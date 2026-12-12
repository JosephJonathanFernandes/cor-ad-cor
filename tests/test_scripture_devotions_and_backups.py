"""Tests for Scripture lookup, new devotions, and journal/bookmark backup endpoints."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.data_sources import scripture
from app.data_sources.devotions import divine_mercy_chaplet, way_of_the_cross
from app.data_sources.scripture import (
    canon_books,
    canon_summary,
    lookup_passage,
    normalize_reference,
)
from app.llm.router import GroqGeminiRouter
from app.main import create_app
from app.middleware import SecurityAndRateLimitMiddleware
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


# --- Scripture ---------------------------------------------------------------


def test_catholic_canon_has_73_books() -> None:
    books = canon_books()
    assert len(books) == 73
    assert sum(b.testament == "Old Testament" for b in books) == 46
    assert sum(b.testament == "New Testament" for b in books) == 27
    assert books[0].name == "Genesis"
    assert books[-1].name == "Revelation"
    assert "Tobit" in {b.name for b in books}

    summary = canon_summary()
    assert summary["total_books"] == 73
    assert summary["old_testament_books"] == 46
    assert summary["new_testament_books"] == 27


def test_normalize_reference_cleans_and_validates() -> None:
    assert normalize_reference("  John   3:16 ") == "John 3:16"
    assert normalize_reference("Psalm 23") == "Psalm 23"
    with pytest.raises(ValueError):
        normalize_reference("")
    with pytest.raises(ValueError):
        normalize_reference("John")


def test_lookup_passage_caches_remote_result(tmp_path: Path, monkeypatch) -> None:
    calls: list[str] = []

    def fake_fetch(reference: str, timeout: float = 8.0):
        calls.append(reference)
        return {
            "reference": "John 3:16",
            "text": "For God so loved the world.",
            "translation_name": "World English Bible",
        }

    monkeypatch.setattr(scripture, "_fetch_remote", fake_fetch)

    first = lookup_passage("John 3:16", cache_dir=tmp_path)
    assert first.source == "live"
    assert first.text == "For God so loved the world."

    second = lookup_passage("John 3:16", cache_dir=tmp_path)
    assert second.source == "cache"
    assert calls == ["John 3:16"]


def test_lookup_passage_offline_without_cache_raises(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="not cached"):
        lookup_passage("John 3:16", cache_dir=tmp_path, offline=True)


# --- Devotions ---------------------------------------------------------------


def test_way_of_the_cross_is_complete() -> None:
    way = way_of_the_cross()
    assert way.opening
    assert way.closing
    assert [s.number for s in way.stations] == list(range(1, 15))
    for station in way.stations:
        assert station.title
        assert station.scripture
        assert station.meditation
        assert station.prayer


def test_divine_mercy_chaplet_is_complete() -> None:
    chaplet = divine_mercy_chaplet()
    assert len(chaplet.decades) == 5
    assert "Eternal Father" in chaplet.decade_invocation
    assert "sorrowful Passion" in chaplet.short_invocation
    assert "Jesus, I trust in You." in chaplet.closing
    for decade in chaplet.decades:
        assert decade.mystery
        assert decade.meditation


# --- API ---------------------------------------------------------------------


def test_scripture_and_devotion_endpoints(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        scripture,
        "_fetch_remote",
        lambda reference, timeout=8.0: {
            "reference": reference,
            "text": "The Lord is my shepherd; I shall not want.",
            "translation_name": "World English Bible",
        },
    )
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        books = client.get("/api/v1/bible/books")
        assert books.status_code == 200
        assert books.json()["total_books"] == 73

        passage = client.get("/api/v1/bible/passage", params={"reference": "Psalm 23"})
        assert passage.status_code == 200
        assert "shepherd" in passage.json()["text"]

        cached = client.get("/api/v1/bible/passage", params={"reference": "Psalm 23"})
        assert cached.json()["source"] == "cache"

        stations = client.get("/api/v1/devotions/stations")
        assert stations.status_code == 200
        assert len(stations.json()["stations"]) == 14

        mercy = client.get("/api/v1/devotions/divine-mercy")
        assert mercy.status_code == 200
        assert len(mercy.json()["decades"]) == 5


def test_memory_entry_delete_endpoint(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    entry = service.journal.add_entry(
        liturgical_date="2026-12-10",
        season="Advent",
        entry_type="checkin",
        user_note="A short note to forget.",
    )
    app = create_app(service_override=service, rate_limit_per_minute=0)

    with TestClient(app) as client:
        deleted = client.delete(f"/api/v1/memory/{entry.id}")
        assert deleted.status_code == 200
        assert deleted.json() == {"status": "deleted", "id": entry.id}

        missing = client.delete(f"/api/v1/memory/{entry.id}")
        assert missing.status_code == 404


def test_bookmark_export_import_roundtrip(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/bookmarks",
            json={
                "liturgical_date": "2026-12-10",
                "category": "daily",
                "title": "Advent reflection",
                "content": "Stay awake, for you know neither the day nor the hour.",
                "ccc_citations": ["CCC §672"],
            },
        )
        assert created.status_code == 200
        bookmark_id = created.json()["id"]

        exported = client.get("/api/v1/bookmarks/export")
        assert exported.status_code == 200
        payload = exported.json()
        assert payload["total_bookmarks"] == 1

        assert client.delete(f"/api/v1/bookmarks/{bookmark_id}").status_code == 200
        assert client.get("/api/v1/bookmarks").json()["total"] == 0

        imported = client.post("/api/v1/bookmarks/import", json=payload)
        assert imported.status_code == 200
        assert imported.json()["imported_bookmarks"] == 1
        assert client.get("/api/v1/bookmarks").json()["total"] == 1


def test_rate_limit_headers_and_429() -> None:
    app = FastAPI()
    app.add_middleware(SecurityAndRateLimitMiddleware, requests_per_minute=2)

    @app.get("/api/v1/daily/test")
    def _limited() -> dict[str, bool]:
        return {"ok": True}

    with TestClient(app) as client:
        first = client.get("/api/v1/daily/test")
        second = client.get("/api/v1/daily/test")
        third = client.get("/api/v1/daily/test")

    assert first.headers["X-RateLimit-Remaining"] == "1"
    assert second.headers["X-RateLimit-Remaining"] == "0"
    assert third.status_code == 429
    assert third.headers["X-RateLimit-Remaining"] == "0"
    assert third.headers["Retry-After"] == "60"
