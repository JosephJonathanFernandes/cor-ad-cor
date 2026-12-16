"""Tests for scheduled Telegram reminders and verse-level Scripture responses."""

from __future__ import annotations

import asyncio
import datetime as dt
from pathlib import Path

from app.config import Settings
from app.data_sources import scripture
from app.data_sources.scripture import lookup_passage
from app.delivery.reminders import (
    build_reminder_text,
    due_targets,
    next_delay_seconds,
    parse_hhmm,
    run_reminders,
)
from app.llm.router import GroqGeminiRouter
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


# --- Reminder scheduling -----------------------------------------------------


def test_parse_hhmm() -> None:
    assert parse_hhmm("07:30") == dt.time(7, 30)
    assert parse_hhmm(" 21:05 ") == dt.time(21, 5)
    assert parse_hhmm("") is None
    assert parse_hhmm("not-a-time") is None
    assert parse_hhmm("25:00") is None


def test_next_delay_seconds() -> None:
    now = dt.datetime(2026, 12, 16, 6, 0)
    assert next_delay_seconds(now, [dt.time(7, 30)]) == 5400
    # A time already passed today rolls to tomorrow.
    assert next_delay_seconds(now, [dt.time(5, 0)]) == 23 * 3600
    # The earliest upcoming target wins.
    assert next_delay_seconds(now, [dt.time(21, 0), dt.time(7, 30)]) == 5400


def test_due_targets_window() -> None:
    now = dt.datetime(2026, 12, 16, 7, 30, 20)
    assert due_targets(now, [dt.time(7, 30), dt.time(21, 0)]) == [dt.time(7, 30)]
    assert due_targets(now, [dt.time(21, 0)]) == []


def test_build_reminder_text_includes_day_and_intentions(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    service.journal.add_intention(text="For my grandmother")

    morning = build_reminder_text("morning", service, offline=True)
    assert "Good morning" in morning
    assert "For my grandmother" in morning

    evening = build_reminder_text("evening", service, offline=True)
    assert "Good evening" in evening
    assert "/examen" in evening


def test_run_reminders_is_a_noop_without_configuration(tmp_path: Path) -> None:
    service = _make_service(tmp_path)
    asyncio.run(run_reminders(settings=service.settings, service=service))

    configured = service.settings.model_copy(update={"reminder_morning_time": "07:30"})
    asyncio.run(run_reminders(settings=configured, service=service))


# --- Verse-level Scripture ---------------------------------------------------


def test_legacy_cache_without_verses_refreshes_when_online(tmp_path: Path, monkeypatch) -> None:
    import json

    from app.data_sources.scripture import _cache_path, normalize_reference

    reference = normalize_reference("John 3:16")
    cache_path = _cache_path(tmp_path, reference)
    cache_path.write_text(
        json.dumps({"reference": "John 3:16", "text": "old text", "translation": "WEB"}),
        encoding="utf-8",
    )

    calls: list[str] = []

    def fake_fetch(reference: str, timeout: float = 8.0):
        calls.append(reference)
        return {
            "reference": reference,
            "text": "new text",
            "translation_name": "World English Bible",
            "verses": [{"book_name": "John", "chapter": 3, "verse": 16, "text": "new text"}],
        }

    monkeypatch.setattr(scripture, "_fetch_remote", fake_fetch)
    refreshed = lookup_passage("John 3:16", cache_dir=tmp_path)
    assert calls == ["John 3:16"]
    assert refreshed.text == "new text"
    assert len(refreshed.verses) == 1

    # Offline keeps serving the legacy cached text instead of failing.
    cache_path.write_text(
        json.dumps({"reference": "John 3:16", "text": "old text", "translation": "WEB"}),
        encoding="utf-8",
    )
    offline = lookup_passage("John 3:16", cache_dir=tmp_path, offline=True)
    assert offline.text == "old text"
    assert offline.verses == ()


def test_lookup_passage_returns_and_caches_verses(tmp_path: Path, monkeypatch) -> None:
    def fake_fetch(reference: str, timeout: float = 8.0):
        return {
            "reference": "John 3:16",
            "text": "For God so loved the world.",
            "translation_name": "World English Bible",
            "verses": [
                {"book_name": "John", "chapter": 3, "verse": 16, "text": "For God so loved the world."},
                {"book_name": "John", "chapter": 3, "verse": 17, "text": "  "},
                "not-a-verse",
            ],
        }

    monkeypatch.setattr(scripture, "_fetch_remote", fake_fetch)

    live = lookup_passage("John 3:16", cache_dir=tmp_path)
    assert len(live.verses) == 1
    assert live.verses[0].book == "John"
    assert live.verses[0].chapter == 3
    assert live.verses[0].verse == 16

    cached = lookup_passage("John 3:16", cache_dir=tmp_path)
    assert cached.source == "cache"
    assert len(cached.verses) == 1
    assert cached.verses[0].text == "For God so loved the world."
