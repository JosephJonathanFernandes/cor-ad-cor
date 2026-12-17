"""Regression tests for index compatibility, SSE error frames, hardening headers, and stream routing."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.data_sources.liturgy import load_cached_day, offline_sample_day, save_cached_day
from app.llm.router import AllProvidersExhaustedError, GroqGeminiRouter
from app.main import _iter_sse_events, create_app
from app.memory.journal import JournalStore
from app.middleware import SecurityAndRateLimitMiddleware
from app.rag.catechism import CatechismIndex, LocalDeterministicEmbeddings
from app.services.companion import CompanionService

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "ccc" / "ccc_seed.json"


@dataclass
class FakeResponse:
    content: str


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now


def _make_service(tmp_path: Path) -> CompanionService:
    settings = Settings(
        ccc_seed_path=SEED_PATH,
        ccc_index_dir=tmp_path / "idx",
        readings_cache_dir=tmp_path / "cache",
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


# --- CCC index compatibility -------------------------------------------------


def test_index_rebuilds_when_embedding_dimension_changes(tmp_path: Path) -> None:
    index_dir = tmp_path / "idx"
    first = CatechismIndex.load_or_build(
        index_dir=index_dir,
        source_path=SEED_PATH,
        embeddings=LocalDeterministicEmbeddings(dimension=384),
    )
    assert first.index.d == 384
    assert (index_dir / "index_meta.json").exists()

    rebuilt = CatechismIndex.load_or_build(
        index_dir=index_dir,
        source_path=SEED_PATH,
        embeddings=LocalDeterministicEmbeddings(dimension=512),
    )
    assert rebuilt.index.d == 512


def test_search_reports_clear_error_on_embedding_mismatch() -> None:
    index = CatechismIndex.build_from_json(SEED_PATH, LocalDeterministicEmbeddings(384))
    mismatched = CatechismIndex(
        index=index.index,
        hits=index.hits,
        embeddings=LocalDeterministicEmbeddings(256),
    )
    with pytest.raises(ValueError, match="Embedding dimension mismatch"):
        mismatched.search("prayer and contemplation", k=2)


# --- SSE error frames --------------------------------------------------------


def test_sse_events_convert_unexpected_failure_to_error_frame() -> None:
    def boom():
        yield "chunk", "hello"
        raise RuntimeError("provider connection dropped")

    frames = list(_iter_sse_events(boom()))
    assert frames[0].startswith("event: chunk")
    assert "event: error" in frames[-1]
    assert "interrupted" in frames[-1]


def test_sse_events_surface_provider_exhaustion_detail() -> None:
    def exhausted():
        raise AllProvidersExhaustedError("no keys configured")
        yield  # pragma: no cover - keeps this a generator

    frames = list(_iter_sse_events(exhausted()))
    assert "event: error" in frames[0]
    assert "no keys configured" in frames[0]


def test_sse_events_close_source_generator() -> None:
    closed: list[bool] = []

    def source():
        try:
            yield "chunk", "one"
        finally:
            closed.append(True)

    list(_iter_sse_events(source()))
    assert closed == [True]


# --- Middleware hardening ----------------------------------------------------


def test_security_headers_are_applied(tmp_path: Path) -> None:
    app = create_app(service_override=_make_service(tmp_path), rate_limit_per_minute=0)
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert "camera=()" in response.headers["Permissions-Policy"]
    assert "Strict-Transport-Security" not in response.headers


def test_stale_rate_limit_buckets_are_pruned() -> None:
    clock = FakeClock()
    middleware = SecurityAndRateLimitMiddleware(
        app=lambda scope, receive, send: None,
        requests_per_minute=5,
        clock=clock,
    )
    middleware._buckets["stale"].append(clock.now - 120)
    middleware._buckets["fresh"].append(clock.now)

    middleware._prune_stale_buckets(clock.now)

    assert "stale" not in middleware._buckets
    assert "fresh" in middleware._buckets


# --- Storage robustness ------------------------------------------------------


def test_cached_liturgical_day_roundtrip_leaves_no_temp_file(tmp_path: Path) -> None:
    day = offline_sample_day(dt.date(2026, 1, 2))
    save_cached_day(tmp_path, day)

    assert list(tmp_path.glob("*.tmp")) == []
    loaded = load_cached_day(tmp_path, dt.date(2026, 1, 2))
    assert loaded is not None
    assert loaded.date == day.date


def test_cache_write_failure_is_nonfatal(tmp_path: Path, monkeypatch) -> None:
    import app.data_sources.liturgy as liturgy

    day = offline_sample_day(dt.date(2026, 1, 2))

    def locked_replace(*args, **kwargs):
        raise PermissionError("file locked by another process")

    monkeypatch.setattr(liturgy.os, "replace", locked_replace)
    liturgy.save_cached_day(tmp_path, day)  # must not raise

    assert list(tmp_path.glob("*.tmp")) == []


def test_journal_tolerates_corrupt_json_columns(tmp_path: Path) -> None:
    store = JournalStore(tmp_path / "memory.db")
    with store._connection() as conn:
        conn.execute(
            """
            INSERT INTO journal_entries (
                created_at, liturgical_date, season, entry_type,
                user_note, themes_json, ccc_citations_json
            ) VALUES ('now', '2026-01-01', 'Ordinary Time', 'checkin', 'note', '{bad', 'also bad')
            """
        )
        conn.commit()

    entries = store.list_entries()
    assert entries[0].themes == []
    assert entries[0].ccc_citations == []


# --- Streaming LLM router ----------------------------------------------------


def test_stream_rotates_keys_after_immediate_failure() -> None:
    calls: list[str] = []

    def groq_factory(api_key: str, model: str, temperature: float):
        class _Client:
            def stream(self, messages):
                calls.append(api_key)
                if api_key == "k1":
                    raise RuntimeError("429 rate_limit_exceeded")
                yield FakeResponse(content="part one ")
                yield FakeResponse(content="part two")

        return _Client()

    router = GroqGeminiRouter(groq_keys=["k1", "k2"], groq_factory=groq_factory)
    chunks = list(router.stream("sys", "usr"))

    assert calls == ["k1", "k2"]
    assert "".join(piece for piece, _ in chunks) == "part one part two"
    assert chunks[-1][1].key_slot == "groq_key_2"


def test_stream_falls_back_to_gemini_when_groq_fails() -> None:
    def groq_factory(api_key: str, model: str, temperature: float):
        class _Failing:
            def stream(self, messages):
                raise RuntimeError("quota exceeded")

        return _Failing()

    def gemini_factory(api_key: str, model: str, temperature: float):
        class _Gemini:
            def stream(self, messages):
                yield FakeResponse(content="gemini chunk")

        return _Gemini()

    router = GroqGeminiRouter(
        groq_keys=["k1"],
        gemini_api_key="gem-key",
        groq_factory=groq_factory,
        gemini_factory=gemini_factory,
    )
    chunks = list(router.stream("sys", "usr"))

    assert [meta.provider for _, meta in chunks] == ["gemini"]
    assert chunks[0][1].key_slot == "gemini_fallback"


def test_stream_does_not_rotate_after_partial_output() -> None:
    def groq_factory(api_key: str, model: str, temperature: float):
        class _Client:
            def stream(self, messages):
                yield FakeResponse(content="partial")
                raise RuntimeError("connection dropped mid-stream")

        return _Client()

    router = GroqGeminiRouter(groq_keys=["k1", "k2"], groq_factory=groq_factory)
    stream = router.stream("sys", "usr")

    assert next(stream)[0] == "partial"
    with pytest.raises(RuntimeError, match="mid-stream"):
        next(stream)
