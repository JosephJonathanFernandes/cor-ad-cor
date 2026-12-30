"""Exercise every Cor ad Cor API endpoint against a throwaway service graph."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from app.config import Settings
from app.data_sources import scripture
from app.delivery.audio import VoiceNoteSynthesizer
from app.llm.router import GroqGeminiRouter
from app.main import create_app
from app.rag.catechism import CatechismIndex, LocalDeterministicEmbeddings
from app.services.companion import CompanionService

SEED = ROOT / "data" / "ccc" / "ccc_seed.json"
results: list[tuple[str, str, str]] = []


def check(name: str, fn) -> None:
    try:
        fn()
        results.append((name, "PASS", ""))
    except Exception as exc:
        results.append((name, "FAIL", f"{type(exc).__name__}: {exc}"))


def read_sse(c: TestClient, method: str, path: str, **kwargs) -> str:
    with c.stream(method, path, **kwargs) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"{path} -> {resp.status_code}")
        return "".join(resp.iter_text())


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    settings = Settings(
        ccc_seed_path=SEED,
        ccc_index_dir=base / "idx",
        readings_cache_dir=base / "cache",
        scripture_cache_dir=base / "scripture",
        data_dir=base / "data",
        journal_db_path=base / "journal" / "memory.db",
        audio_cache_dir=base / "audio",
    )
    index = CatechismIndex.load_or_build(
        index_dir=settings.ccc_index_dir,
        source_path=SEED,
        embeddings=LocalDeterministicEmbeddings(),
    )
    service = CompanionService(
        settings=settings,
        router=GroqGeminiRouter(groq_keys=[], gemini_api_key=""),
        ccc_index=index,
    )

    async def fake_synth(spoken: str, voice: str, rate: str, out_path: Path) -> Path:
        out_path.write_bytes(b"ID3FAKE_MP3")
        return out_path

    synthesizer = VoiceNoteSynthesizer(cache_dir=settings.audio_cache_dir, synthesizer=fake_synth)
    scripture._fetch_remote = lambda reference, timeout=8.0: {
        "reference": reference,
        "text": "The Lord is my shepherd.",
        "translation_name": "World English Bible",
        "verses": [
            {"book_name": "Psalms", "chapter": 23, "verse": 1, "text": "The Lord is my shepherd."}
        ],
    }

    app = create_app(
        service_override=service,
        synthesizer_override=synthesizer,
        rate_limit_per_minute=0,
    )

    with TestClient(app) as c:
        # --- Pages & meta ---
        check("GET /", lambda: c.get("/").raise_for_status())
        check("GET /health", lambda: c.get("/health").raise_for_status())
        check("GET /robots.txt", lambda: c.get("/robots.txt").raise_for_status())
        check("GET /openapi.json", lambda: c.get("/openapi.json").raise_for_status())
        check("GET /docs", lambda: c.get("/docs").raise_for_status())
        check("GET /static/app.js", lambda: c.get("/static/app.js").raise_for_status())
        check("GET /static/styles.css", lambda: c.get("/static/styles.css").raise_for_status())
        check("GET /static/manifest.json", lambda: c.get("/static/manifest.json").raise_for_status())

        # --- Read-only content endpoints ---
        check(
            "GET /api/v1/liturgy",
            lambda: c.get("/api/v1/liturgy", params={"offline": True}).raise_for_status(),
        )
        check("GET /api/v1/rosary", lambda: c.get("/api/v1/rosary").raise_for_status())
        check("GET /api/v1/prayers", lambda: c.get("/api/v1/prayers").raise_for_status())
        check(
            "GET /api/v1/prayers?moment",
            lambda: c.get("/api/v1/prayers", params={"moment": "core"}).raise_for_status(),
        )
        check(
            "GET /api/v1/hours",
            lambda: c.get("/api/v1/hours", params={"hour": 7}).raise_for_status(),
        )
        check(
            "GET /api/v1/calendar",
            lambda: c.get(
                "/api/v1/calendar",
                params={"year": 2026, "month": 12, "offline": True},
            ).raise_for_status(),
        )
        check(
            "GET /api/v1/saints/search",
            lambda: c.get(
                "/api/v1/saints/search",
                params={"q": "Assumption", "year": 2026, "offline": True},
            ).raise_for_status(),
        )
        check("GET /api/v1/bible/books", lambda: c.get("/api/v1/bible/books").raise_for_status())
        check(
            "GET /api/v1/bible/passage",
            lambda: c.get(
                "/api/v1/bible/passage",
                params={"reference": "Psalm 23"},
            ).raise_for_status(),
        )
        check(
            "GET /api/v1/bible/passage (cached)",
            lambda: c.get(
                "/api/v1/bible/passage",
                params={"reference": "Psalm 23"},
            ).raise_for_status(),
        )
        check(
            "GET /api/v1/devotions/stations",
            lambda: c.get("/api/v1/devotions/stations").raise_for_status(),
        )
        check(
            "GET /api/v1/devotions/divine-mercy",
            lambda: c.get("/api/v1/devotions/divine-mercy").raise_for_status(),
        )
        check(
            "GET /api/v1/devotions/holy-hour",
            lambda: c.get("/api/v1/devotions/holy-hour").raise_for_status(),
        )
        check(
            "GET /api/v1/devotions/seven-sorrows",
            lambda: c.get("/api/v1/devotions/seven-sorrows").raise_for_status(),
        )
        check("GET /api/v1/litanies", lambda: c.get("/api/v1/litanies").raise_for_status())
        check(
            "GET /api/v1/litanies/loreto",
            lambda: c.get("/api/v1/litanies/loreto").raise_for_status(),
        )
        check(
            "GET /api/v1/confession/examination",
            lambda: c.get("/api/v1/confession/examination").raise_for_status(),
        )
        check(
            "GET /api/v1/ccc/search",
            lambda: c.get("/api/v1/ccc/search", params={"q": "mercy"}).raise_for_status(),
        )
        check("GET /api/v1/ccc/2729", lambda: c.get("/api/v1/ccc/2729").raise_for_status())
        check(
            "GET /api/v1/ccc/plan",
            lambda: c.get("/api/v1/ccc/plan", params={"date": "2026-12-19"}).raise_for_status(),
        )
        check(
            "GET /api/v1/bible/plan",
            lambda: c.get("/api/v1/bible/plan", params={"date": "2026-12-19"}).raise_for_status(),
        )
        check(
            "GET /api/v1/daily (demo)",
            lambda: c.get(
                "/api/v1/daily",
                params={"offline": True, "demo": True},
            ).raise_for_status(),
        )
        check(
            "GET /api/v1/daily/stream (demo)",
            lambda: read_sse(
                c,
                "GET",
                "/api/v1/daily/stream",
                params={"offline": True, "demo": True},
            ),
        )
        check("GET /api/v1/rhythm", lambda: c.get("/api/v1/rhythm").raise_for_status())
        check("GET /api/v1/streaks", lambda: c.get("/api/v1/streaks").raise_for_status())
        check(
            "GET /api/v1/prayer-journal",
            lambda: c.get("/api/v1/prayer-journal").raise_for_status(),
        )
        check(
            "GET /api/v1/search",
            lambda: c.get("/api/v1/search", params={"q": "peace"}).raise_for_status(),
        )
        check("GET /api/v1/prayer-rule", lambda: c.get("/api/v1/prayer-rule").raise_for_status())
        check("GET /api/v1/review", lambda: c.get("/api/v1/review").raise_for_status())
        check(
            "GET /api/v1/day/verse",
            lambda: c.get(
                "/api/v1/day/verse",
                params={"date": "2026-12-30", "offline": True},
            ).raise_for_status(),
        )
        check(
            "GET /api/v1/day/timeline",
            lambda: c.get(
                "/api/v1/day/timeline",
                params={"date": "2026-12-30", "offline": True},
            ).raise_for_status(),
        )
        check(
            "GET /api/v1/day/pack",
            lambda: c.get(
                "/api/v1/day/pack",
                params={"date": "2026-12-30", "offline": True},
            ).raise_for_status(),
        )
        check("GET /api/v1/data/summary", lambda: c.get("/api/v1/data/summary").raise_for_status())
        check("GET /api/v1/memory", lambda: c.get("/api/v1/memory").raise_for_status())
        check(
            "GET /api/v1/memory/export",
            lambda: c.get("/api/v1/memory/export").raise_for_status(),
        )
        check("GET /api/v1/bookmarks", lambda: c.get("/api/v1/bookmarks").raise_for_status())
        check(
            "GET /api/v1/bookmarks/export",
            lambda: c.get("/api/v1/bookmarks/export").raise_for_status(),
        )
        check("GET /api/v1/intentions", lambda: c.get("/api/v1/intentions").raise_for_status())
        check("GET /api/v1/novenas", lambda: c.get("/api/v1/novenas").raise_for_status())
        check(
            "GET /api/v1/novenas/templates",
            lambda: c.get("/api/v1/novenas/templates").raise_for_status(),
        )
        check(
            "GET /api/v1/prayers/custom",
            lambda: c.get("/api/v1/prayers/custom").raise_for_status(),
        )
        check("GET /api/v1/data/export", lambda: c.get("/api/v1/data/export").raise_for_status())

        # --- Companion flows (demo mode, no LLM keys) ---
        check(
            "POST /api/v1/checkin (demo)",
            lambda: c.post(
                "/api/v1/checkin",
                json={"message": "I feel worn out today.", "offline": True, "demo": True},
            ).raise_for_status(),
        )
        check(
            "POST /api/v1/checkin/stream (demo)",
            lambda: read_sse(
                c,
                "POST",
                "/api/v1/checkin/stream",
                json={"message": "I feel worn out today.", "offline": True, "demo": True},
            ),
        )
        check(
            "POST /api/v1/examen (demo)",
            lambda: c.post(
                "/api/v1/examen",
                json={"gratitude": "Coffee", "offline": True, "demo": True},
            ).raise_for_status(),
        )
        check(
            "POST /api/v1/examen/stream (demo)",
            lambda: read_sse(
                c,
                "POST",
                "/api/v1/examen/stream",
                json={"gratitude": "Coffee", "offline": True, "demo": True},
            ),
        )
        check(
            "POST /api/v1/confession-prep (demo)",
            lambda: c.post(
                "/api/v1/confession-prep",
                json={"focus_area": "patience", "offline": True, "demo": True},
            ).raise_for_status(),
        )
        check(
            "POST /api/v1/confession-prep/stream (demo)",
            lambda: read_sse(
                c,
                "POST",
                "/api/v1/confession-prep/stream",
                json={"focus_area": "patience", "offline": True, "demo": True},
            ),
        )
        check(
            "POST /api/v1/lectio (demo)",
            lambda: c.post(
                "/api/v1/lectio",
                json={"offline": True, "demo": True},
            ).raise_for_status(),
        )
        check(
            "POST /api/v1/lectio/stream (demo)",
            lambda: read_sse(
                c,
                "POST",
                "/api/v1/lectio/stream",
                json={"offline": True, "demo": True},
            ),
        )

        # --- Audio ---
        check(
            "POST /api/v1/audio/script",
            lambda: c.post(
                "/api/v1/audio/script",
                json={"text": "See [CCC §2729]."},
            ).raise_for_status(),
        )
        check(
            "POST /api/v1/audio/voice-note",
            lambda: c.post(
                "/api/v1/audio/voice-note",
                json={"text": "A short spoken note."},
            ).raise_for_status(),
        )

        # --- Telegram webhook (dispatch disabled) ---
        check(
            "POST /api/v1/telegram/webhook",
            lambda: c.post(
                "/api/v1/telegram/webhook",
                params={"send": False},
                json={"message": {"chat": {"id": 1}, "text": "/start"}},
            ).raise_for_status(),
        )

        # --- Bookmarks roundtrip ---
        def bookmark_roundtrip() -> None:
            created = c.post(
                "/api/v1/bookmarks",
                json={
                    "liturgical_date": "2026-12-19",
                    "category": "daily",
                    "title": "Smoke bookmark",
                    "content": "A saved reflection for the sweep.",
                },
            )
            created.raise_for_status()
            bookmark_id = created.json()["id"]
            exported = c.get("/api/v1/bookmarks/export").json()
            c.delete(f"/api/v1/bookmarks/{bookmark_id}").raise_for_status()
            c.post("/api/v1/bookmarks/import", json=exported).raise_for_status()
            listed = c.get("/api/v1/bookmarks").json()["bookmarks"]
            restored = next(b for b in listed if b["title"] == "Smoke bookmark")
            c.delete(f"/api/v1/bookmarks/{restored['id']}").raise_for_status()

        check("bookmark create/export/delete/import/delete", bookmark_roundtrip)

        # --- Journal entry roundtrip ---
        def journal_roundtrip() -> None:
            c.post(
                "/api/v1/memory/import",
                json={
                    "entries": [
                        {
                            "liturgical_date": "2026-12-19",
                            "season": "Advent",
                            "entry_type": "checkin",
                            "user_note": "Sweep entry",
                        }
                    ]
                },
            ).raise_for_status()
            entries = c.get("/api/v1/memory").json()["recent_entries"]
            entry = next(e for e in entries if e["user_note"] == "Sweep entry")
            patched = c.patch(
                f"/api/v1/memory/{entry['id']}",
                json={"user_note": "Sweep entry edited"},
            )
            patched.raise_for_status()
            if patched.json()["user_note"] != "Sweep entry edited":
                raise RuntimeError("memory entry was not updated")
            c.delete(f"/api/v1/memory/{entry['id']}").raise_for_status()

        check("journal import/list/patch/delete", journal_roundtrip)

        # --- Reading plans ---
        def plan_roundtrip() -> None:
            ccc = c.put("/api/v1/ccc/plan", json={"date": "2026-12-19", "completed": True})
            ccc.raise_for_status()
            if ccc.json()["completed"] is not True:
                raise RuntimeError("CCC plan was not completed")
            c.put(
                "/api/v1/ccc/plan",
                json={"date": "2026-12-19", "completed": False},
            ).raise_for_status()

            nt = c.put("/api/v1/bible/plan", json={"date": "2026-12-19", "completed": True})
            nt.raise_for_status()
            if nt.json()["completed"] is not True:
                raise RuntimeError("NT plan was not completed")
            c.put(
                "/api/v1/bible/plan",
                json={"date": "2026-12-19", "completed": False},
            ).raise_for_status()

        check("CCC + NT plan complete/incomplete", plan_roundtrip)

        # --- Intentions roundtrip ---
        def intention_roundtrip() -> None:
            created = c.post("/api/v1/intentions", json={"text": "Sweep intention"})
            created.raise_for_status()
            intention_id = created.json()["id"]
            answered = c.patch(
                f"/api/v1/intentions/{intention_id}",
                json={"status": "answered"},
            )
            answered.raise_for_status()
            if answered.json()["status"] != "answered":
                raise RuntimeError("intention was not answered")
            c.delete(f"/api/v1/intentions/{intention_id}").raise_for_status()

        check("intention create/answer/delete", intention_roundtrip)

        # --- Novena roundtrip ---
        def novena_roundtrip() -> None:
            created = c.post(
                "/api/v1/novenas",
                json={
                    "title": "Sweep novena",
                    "prayer": "Come, Holy Spirit.",
                    "daily_intentions": ["One"],
                },
            )
            created.raise_for_status()
            novena_id = created.json()["id"]
            prayed = c.post(f"/api/v1/novenas/{novena_id}/pray")
            prayed.raise_for_status()
            if prayed.json()["days_completed"] != 1:
                raise RuntimeError("novena day was not recorded")
            c.delete(f"/api/v1/novenas/{novena_id}").raise_for_status()

        check("novena create/pray/delete", novena_roundtrip)

        # --- Custom prayer roundtrip ---
        def custom_prayer_roundtrip() -> None:
            created = c.post(
                "/api/v1/prayers/custom",
                json={"title": "Sweep prayer", "text": "Lord, be near."},
            )
            created.raise_for_status()
            c.delete(f"/api/v1/prayers/custom/{created.json()['id']}").raise_for_status()

        check("custom prayer create/delete", custom_prayer_roundtrip)

        # --- Full backup restore ---
        def full_backup_roundtrip() -> None:
            c.post("/api/v1/intentions", json={"text": "Backup intention"}).raise_for_status()
            backup = c.get("/api/v1/data/export").json()
            restored = c.post("/api/v1/data/import", json=backup)
            restored.raise_for_status()
            if any(count != 0 for count in restored.json()["imported"].values()):
                raise RuntimeError("restoring an identical backup should import nothing")
            for item in c.get("/api/v1/intentions").json()["intentions"]:
                c.delete(f"/api/v1/intentions/{item['id']}").raise_for_status()

        check("full backup export/import (dedupe)", full_backup_roundtrip)

        # --- Unified search, prayer rule, and annual review ---
        def rule_roundtrip() -> None:
            updated = c.put(
                "/api/v1/prayer-rule",
                json={
                    "date": "2026-12-29",
                    "practice": "Morning offering",
                    "completed": True,
                },
            )
            updated.raise_for_status()
            if "Morning offering" not in updated.json()["completed"]:
                raise RuntimeError("practice was not checked")
            c.put(
                "/api/v1/prayer-rule",
                json={"date": "2026-12-29", "practice": "Morning offering", "completed": False},
            ).raise_for_status()

        check("prayer rule check/uncheck", rule_roundtrip)

        def wipe_roundtrip() -> None:
            c.post("/api/v1/intentions", json={"text": "Wipe verification"}).raise_for_status()
            summary = c.get("/api/v1/data/summary").json()
            if summary["total"] < 1:
                raise RuntimeError("summary did not count the new intention")
            c.delete("/api/v1/data").raise_for_status()
            if c.get("/api/v1/data/summary").json()["total"] != 0:
                raise RuntimeError("wipe did not clear all data")

        check("full personal data wipe", wipe_roundtrip)

failed = [r for r in results if r[1] == "FAIL"]
for name, status, detail in results:
    print(f"[{status}] {name}" + (f"  ->  {detail}" if detail else ""))
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
raise SystemExit(1 if failed else 0)
