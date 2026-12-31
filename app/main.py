"""FastAPI entry point for Cor ad Cor (Phases 1–4 Web App, Core API, Audio & Telegram)."""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import secrets
from contextlib import asynccontextmanager, suppress
from dataclasses import asdict
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import __version__
from app.config import get_settings
from app.data_sources.calendar_view import get_liturgical_month, search_liturgical_year
from app.data_sources.devotions import (
    divine_mercy_chaplet,
    holy_hour,
    seven_sorrows_rosary,
    way_of_the_cross,
)
from app.data_sources.examination import examination_of_conscience
from app.data_sources.hours import get_prayer_for_hour
from app.data_sources.litanies import find_litany, get_litanies
from app.data_sources.novenas import novena_templates
from app.data_sources.obligations import obligations_for_month
from app.data_sources.prayers import list_prayers
from app.data_sources.rosary import get_rosary_for_date
from app.data_sources.scripture import canon_summary, lookup_passage
from app.data_sources.seasons import get_season_guide
from app.delivery.audio import (
    VoiceNoteSynthesizer,
    estimate_duration_seconds,
    prepare_spoken_script,
)
from app.delivery.reminders import run_reminders
from app.delivery.telegram_bot import TelegramCompanionBot
from app.llm.router import AllProvidersExhaustedError
from app.middleware import SecurityAndRateLimitMiddleware
from app.rag.catechism import CatechismHit
from app.services.ccc_plan import PLAN_NAME, build_ccc_plan_day
from app.services.companion import CompanionReply, CompanionService
from app.services.day_journey import build_day_timeline, verse_of_the_day
from app.services.nt_plan import PLAN_NAME as NT_PLAN_NAME
from app.services.nt_plan import build_nt_plan_day
from app.services.prayer_rule import DEFAULT_PRACTICES, load_prayer_rule
from app.services.review import build_annual_review
from app.services.rhythm import build_prayer_rhythm
from app.services.search import search_personal_data
from app.services.streaks import build_streak_status

STATIC_DIR = Path(__file__).resolve().parent / "static"
logger = logging.getLogger(__name__)


class CheckInTurn(BaseModel):
    """One prior turn in an in-session check-in spiritual dialogue."""

    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=2500)


class CheckInRequest(BaseModel):
    """Payload for a personal 'Bring Your Day to Today's Mass' check-in."""

    message: str = Field(..., min_length=2, max_length=2000)
    date: dt.date | None = None
    offline: bool = False
    demo: bool = False
    remember: bool = False
    history: list[CheckInTurn] = Field(default_factory=list, max_length=8)


class ExamenRequest(BaseModel):
    """Payload for the 3-minute nightly Ignatian Examen."""

    gratitude: str = Field(default="", max_length=1500)
    consolation: str = Field(default="", max_length=1500)
    desolation: str = Field(default="", max_length=1500)
    date: dt.date | None = None
    offline: bool = False
    demo: bool = False
    remember: bool = True


class ConfessionPrepRequest(BaseModel):
    """Payload for the gentle Confession & Examination of Conscience helper."""

    focus_area: str = Field(default="", max_length=1500)
    date: dt.date | None = None
    offline: bool = False
    demo: bool = False


class AudioVoiceNoteRequest(BaseModel):
    """Payload for converting a reflection into a calm spoken script or MP3 voice-note."""

    text: str = Field(..., min_length=2, max_length=8000)
    voice: str | None = None


class LectioRequest(BaseModel):
    """Payload for guided 4-step Lectio Divina anchored to today's Gospel."""

    selected_phrase: str = Field(default="", max_length=500)
    date: dt.date | None = None
    offline: bool = False
    demo: bool = False


class BookmarkCreateRequest(BaseModel):
    """Payload for saving a favorite companion reflection to local bookmarks."""

    liturgical_date: str = Field(..., min_length=4, max_length=32)
    category: str = Field(..., min_length=2, max_length=40)
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=5, max_length=12000)
    ccc_citations: list[str] = Field(default_factory=list)


class IntentionCreateRequest(BaseModel):
    """Payload for saving a local prayer intention."""

    text: str = Field(..., min_length=2, max_length=500)
    note: str = Field(default="", max_length=1000)


class IntentionUpdateRequest(BaseModel):
    """Payload for answering, reopening, or annotating a prayer intention."""

    status: Literal["open", "answered"] | None = None
    note: str | None = Field(default=None, max_length=1000)


class JournalEntryUpdateRequest(BaseModel):
    """Payload for editing a saved reflection's note fields."""

    user_note: str | None = Field(default=None, max_length=1500)
    consolation: str | None = Field(default=None, max_length=1500)
    desolation: str | None = Field(default=None, max_length=1500)


class PrayerRuleUpdateRequest(BaseModel):
    """Payload for saving a custom prayer rule or marking a practice complete."""

    practices: list[str] | None = Field(default=None, max_length=8)
    practice: str | None = Field(default=None, min_length=2, max_length=80)
    completed: bool = True
    date: dt.date | None = None


class PrayerJournalEntryCreateRequest(BaseModel):
    """Payload for recording a gratitude note or an answered prayer."""

    title: str = Field(..., min_length=2, max_length=140)
    text: str = Field(..., min_length=2, max_length=3000)
    category: str = Field(default="gratitude", max_length=32)
    date: dt.date | None = None
    is_answered: bool = False


class CustomPrayerCreateRequest(BaseModel):
    """Payload for saving a user-authored prayer."""

    title: str = Field(..., min_length=2, max_length=120)
    text: str = Field(..., min_length=2, max_length=4000)
    latin_text: str = Field(default="", max_length=4000)


class ReadingPlanUpdateRequest(BaseModel):
    """Payload for marking one day of a reading plan complete or incomplete."""

    date: dt.date | None = None
    completed: bool = True


class NovenaCreateRequest(BaseModel):
    """Payload for beginning a nine-day novena."""

    title: str = Field(..., min_length=2, max_length=120)
    intention: str = Field(default="", max_length=1000)
    prayer: str = Field(default="", max_length=4000)
    daily_intentions: list[str] = Field(default_factory=list, max_length=9)


def _serialize_ccc_hits(hits: list[CatechismHit]) -> list[dict[str, Any]]:
    return [
        {
            "citation": hit.citation,
            "paragraph": hit.paragraph,
            "section": hit.section,
            "text": hit.text,
            "source_type": hit.source_type,
        }
        for hit in hits
    ]


def _serialize_reply(reply: CompanionReply) -> dict[str, Any]:
    verification = None
    if reply.verification is not None:
        verification = {
            "cited_paragraphs": reply.verification.cited_paragraphs,
            "verified_paragraphs": reply.verification.verified_paragraphs,
            "hydrated_paragraphs": reply.verification.hydrated_paragraphs,
            "unverified_paragraphs": reply.verification.unverified_paragraphs,
            "all_valid": reply.verification.all_valid,
        }
    return {
        "liturgy": reply.liturgy.model_dump(),
        "ccc_citations": _serialize_ccc_hits(reply.ccc_hits),
        "reflection": reply.reflection,
        "crisis_escalated": reply.crisis_escalated,
        "saved_entry_id": reply.saved_entry_id,
        "citation_verification": verification,
        "llm": asdict(reply.llm) if reply.llm else None,
    }


def _iter_sse_events(stream_iter):
    """Render CompanionService stream tuples as SSE frames, converting failures into error events."""
    try:
        for event_name, item in stream_iter:
            if event_name == "context":
                day, hits = item
                body = {
                    "liturgy": day.model_dump(),
                    "ccc_citations": _serialize_ccc_hits(hits),
                }
            elif event_name == "chunk":
                body = {"delta": item}
            else:
                body = _serialize_reply(item)
            yield f"event: {event_name}\ndata: {json.dumps(body, ensure_ascii=False)}\n\n"
    except AllProvidersExhaustedError as exc:
        yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"
    except Exception:
        logger.exception("Companion stream failed")
        yield (
            "event: error\ndata: "
            + json.dumps({"detail": "The companion stream was interrupted. Please try again."})
            + "\n\n"
        )
    finally:
        close = getattr(stream_iter, "close", None)
        if callable(close):
            close()


def _sse_streaming_response(stream_iter) -> StreamingResponse:
    """Wrap a CompanionService stream generator in an SSE StreamingResponse."""
    return StreamingResponse(
        _iter_sse_events(stream_iter),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def create_app(
    service_override: CompanionService | None = None,
    synthesizer_override: VoiceNoteSynthesizer | None = None,
    rate_limit_per_minute: int | None = None,
) -> FastAPI:
    """Application factory supporting dependency injection in tests."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if service_override is not None:
            app.state.companion_service = service_override
            settings = service_override.settings
        else:
            settings = get_settings()
            app.state.companion_service = CompanionService.from_settings(settings)

        app.state.voice_synthesizer = synthesizer_override or VoiceNoteSynthesizer(
            cache_dir=settings.audio_cache_dir,
            voice=settings.tts_voice,
            rate=settings.tts_rate,
        )

        reminder_task: asyncio.Task[None] | None = None
        if settings.reminder_morning_time or settings.reminder_evening_time:
            reminder_task = asyncio.create_task(
                run_reminders(settings=settings, service=app.state.companion_service)
            )
        try:
            yield
        finally:
            if reminder_task is not None:
                reminder_task.cancel()
                with suppress(asyncio.CancelledError):
                    await reminder_task

    application = FastAPI(
        title="Cor ad Cor — Catholic Daily Liturgical Companion",
        version=__version__,
        description=(
            "A local-first Catholic daily companion grounded in Sacred Scripture and the "
            "Catechism of the Catholic Church (CCC §1–2865). Provides today's Mass readings, "
            "liturgical calendar and obligations, devotions, guided prayer flows with citation "
            "verification, and private SQLite-backed spiritual journaling. "
            "Interactive docs: `/docs`; health: `/health`."
        ),
        contact={"name": "Cor ad Cor", "url": "https://github.com/JosephJonathanFernandes/cor-ad-cor"},
        license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
        openapi_tags=[
            {"name": "liturgy", "description": "Daily readings, saints, calendar, and verse/timeline"},
            {"name": "scripture", "description": "Catholic canon, passage lookup, and Bible reading plan"},
            {"name": "catechism", "description": "CCC search, exact lookup, and Catechism-in-a-Year"},
            {"name": "devotions", "description": "Rosary, Stations, Chaplets, Holy Hour, and litanies"},
            {"name": "companion", "description": "Guided spiritual reflections (sync and SSE streaming)"},
            {"name": "personal", "description": "Local journal, bookmarks, intentions, novenas, and backups"},
            {"name": "delivery", "description": "Audio voice-notes and Telegram integration"},
        ],
        lifespan=lifespan,
    )

    rpm = (
        rate_limit_per_minute
        if rate_limit_per_minute is not None
        else (
            service_override.settings.rate_limit_per_minute
            if service_override is not None
            else get_settings().rate_limit_per_minute
        )
    )
    application.add_middleware(SecurityAndRateLimitMiddleware, requests_per_minute=rpm)

    if STATIC_DIR.exists():
        application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    def get_service() -> CompanionService:
        return application.state.companion_service

    def get_synthesizer() -> VoiceNoteSynthesizer:
        return application.state.voice_synthesizer

    @application.get("/robots.txt", include_in_schema=False)
    def robots_txt() -> PlainTextResponse:
        return PlainTextResponse("User-agent: *\nAllow: /\n")

    @application.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        index_file = STATIC_DIR / "index.html"
        if not index_file.exists():
            raise HTTPException(status_code=404, detail="Web UI static index.html not found.")
        return FileResponse(index_file)

    @application.get("/health")
    def health(service: CompanionService = Depends(get_service)) -> dict[str, Any]:
        settings = service.settings
        return {
            "status": "ok",
            "version": __version__,
            "groq_keys_configured": len(settings.get_groq_keys()),
            "gemini_fallback_configured": bool(settings.gemini_api_key.strip()),
            "embedding_provider": settings.resolved_embedding_provider(),
            "ccc_index_ready": (settings.ccc_index_dir / "index.faiss").exists(),
            "ccc_paragraphs_indexed": len(service.ccc_index.paragraph_map),
            "telegram_configured": bool(settings.telegram_bot_token.strip()),
            "reminders_configured": bool(
                settings.reminder_morning_time or settings.reminder_evening_time
            ),
            "tts_voice": settings.tts_voice,
        }

    @application.get("/api/v1/liturgy")
    def get_liturgy_context(
        date: dt.date | None = Query(default=None),
        offline: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        day, ccc_hits = service.liturgy_context(target_date=date, offline=offline)
        return {
            "liturgy": day.model_dump(),
            "season_guide": get_season_guide(day.season, day.colour).to_dict(),
            "ccc_citations": _serialize_ccc_hits(ccc_hits),
        }

    @application.get("/api/v1/rosary")
    def get_daily_rosary(date: dt.date | None = Query(default=None)) -> dict[str, Any]:
        return get_rosary_for_date(date).to_dict()

    @application.get("/api/v1/day/verse")
    def get_verse_of_the_day(
        date: dt.date | None = Query(default=None),
        offline: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        day, hits = service.liturgy_context(target_date=date, offline=offline, ccc_k=3)
        return verse_of_the_day(day, hits)

    @application.get("/api/v1/day/timeline")
    def get_day_timeline(
        date: dt.date | None = Query(default=None),
        offline: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        day = service.get_day(date, offline=offline)
        return build_day_timeline(day=day)

    @application.get("/api/v1/day/pack")
    def get_offline_day_pack(
        date: dt.date | None = Query(default=None),
        offline: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        """One compact response containing everything needed to pray today offline."""
        target = date or dt.date.today()
        day, ccc_hits = service.liturgy_context(target_date=target, offline=offline, ccc_k=4)
        params = {"date": target.isoformat(), "offline": offline}
        return {
            "date": target.isoformat(),
            "liturgy": day.model_dump(),
            "season_guide": get_season_guide(day.season, day.colour).to_dict(),
            "ccc_citations": _serialize_ccc_hits(ccc_hits),
            "rosary": get_rosary_for_date(target).to_dict(),
            "verse": verse_of_the_day(day, ccc_hits),
            "timeline": build_day_timeline(day=day),
            "calendar": get_liturgical_month(
                target.year,
                target.month,
                cache_dir=service.settings.data_dir / "cache",
                offline=offline,
            ),
            "ccc_plan": build_ccc_plan_day(service.ccc_index, service.journal, target).to_dict(),
            "nt_plan": build_nt_plan_day(service.journal, target).to_dict(),
            "params": params,
        }

    @application.get("/api/v1/prayers")
    def get_prayers(moment: str | None = Query(default=None)) -> dict[str, Any]:
        prayers = list_prayers(moment=moment)
        return {
            "moment": moment or "all",
            "prayers": [p.to_dict() for p in prayers],
        }

    @application.get("/api/v1/bible/books")
    def get_bible_books() -> dict[str, Any]:
        return canon_summary()

    @application.get("/api/v1/bible/passage")
    def get_bible_passage(
        reference: str = Query(..., min_length=3, max_length=120),
        offline: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        try:
            passage = lookup_passage(
                reference,
                cache_dir=service.settings.scripture_cache_dir,
                offline=offline,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return passage.to_dict()

    @application.get("/api/v1/bible/plan")
    def get_nt_reading_plan(
        date: dt.date | None = Query(default=None),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        return build_nt_plan_day(service.journal, date or dt.date.today()).to_dict()

    @application.put("/api/v1/bible/plan")
    def update_nt_reading_plan(
        payload: ReadingPlanUpdateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        target = payload.date or dt.date.today()
        service.journal.set_plan_day(NT_PLAN_NAME, target.isoformat(), payload.completed)
        return build_nt_plan_day(service.journal, target).to_dict()

    @application.get("/api/v1/devotions/stations")
    def get_stations_of_the_cross() -> dict[str, Any]:
        return way_of_the_cross().to_dict()

    @application.get("/api/v1/devotions/divine-mercy")
    def get_divine_mercy_chaplet() -> dict[str, Any]:
        return divine_mercy_chaplet().to_dict()

    @application.get("/api/v1/devotions/holy-hour")
    def get_eucharistic_holy_hour() -> dict[str, Any]:
        return holy_hour().to_dict()

    @application.get("/api/v1/devotions/seven-sorrows")
    def get_seven_sorrows_rosary() -> dict[str, Any]:
        return seven_sorrows_rosary().to_dict()

    @application.get("/api/v1/litanies")
    def list_litanies() -> dict[str, Any]:
        litanies = get_litanies()
        return {"total": len(litanies), "litanies": [litany.to_dict() for litany in litanies]}

    @application.get("/api/v1/litanies/{slug}")
    def get_litany(slug: str) -> dict[str, Any]:
        litany = find_litany(slug)
        if litany is None:
            raise HTTPException(status_code=404, detail=f"Litany '{slug}' not found.")
        return litany.to_dict()

    @application.get("/api/v1/prayers/custom")
    def list_custom_prayers(
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        prayers = service.journal.list_custom_prayers()
        return {"total": len(prayers), "prayers": [asdict(prayer) for prayer in prayers]}

    @application.post("/api/v1/prayers/custom")
    def create_custom_prayer(
        payload: CustomPrayerCreateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        try:
            prayer = service.journal.add_custom_prayer(
                title=payload.title,
                text=payload.text,
                latin_text=payload.latin_text,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return asdict(prayer)

    @application.delete("/api/v1/prayers/custom/{prayer_id}")
    def delete_custom_prayer(
        prayer_id: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        if not service.journal.delete_custom_prayer(prayer_id):
            raise HTTPException(status_code=404, detail=f"Custom prayer {prayer_id} not found.")
        return {"status": "deleted", "id": prayer_id}

    @application.get("/api/v1/hours")
    def get_liturgical_hour_prayer(
        hour: int | None = Query(default=None, ge=0, le=23),
        season: str = Query(default="Ordinary Time"),
    ) -> dict[str, Any]:
        resolved_hour = hour if hour is not None else dt.datetime.now().hour
        return get_prayer_for_hour(resolved_hour, season=season).to_dict()

    @application.get("/api/v1/calendar")
    def get_calendar_month(
        year: int | None = Query(default=None, ge=1970, le=2100),
        month: int | None = Query(default=None, ge=1, le=12),
        offline: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        today = dt.date.today()
        resolved_year = year or today.year
        resolved_month = month or today.month
        month_view = get_liturgical_month(
            resolved_year,
            resolved_month,
            cache_dir=service.settings.data_dir / "cache",
            offline=offline,
        )
        obligations = obligations_for_month(resolved_year, resolved_month)
        for day in month_view.get("days", []):
            item = obligations.get(str(day.get("date", "")))
            if item is not None:
                day["obligations"] = item.to_dict()
        month_view["region_note"] = (
            "Holy days, fasting, and abstinence follow United States norms; "
            "check your local diocese for transfers and dispensations."
        )
        return month_view

    @application.get("/api/v1/saints/search")
    def search_saints(
        q: str = Query(..., min_length=2, max_length=80),
        year: int | None = Query(default=None, ge=1970, le=2100),
        offline: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        resolved_year = year or dt.date.today().year
        results = search_liturgical_year(
            q,
            year=resolved_year,
            cache_dir=service.settings.data_dir / "cache",
            offline=offline,
        )
        return {"query": q, "year": resolved_year, "total": len(results), "results": results}

    @application.get("/api/v1/daily")
    def get_daily_briefing(
        date: dt.date | None = Query(default=None),
        offline: bool = Query(default=False),
        demo: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        try:
            reply = service.daily_briefing(target_date=date, offline=offline, demo=demo)
        except AllProvidersExhaustedError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return _serialize_reply(reply)

    @application.get("/api/v1/daily/stream")
    def stream_daily_briefing(
        date: dt.date | None = Query(default=None),
        offline: bool = Query(default=False),
        demo: bool = Query(default=False),
        service: CompanionService = Depends(get_service),
    ) -> StreamingResponse:
        return _sse_streaming_response(
            service.stream_daily_briefing(target_date=date, offline=offline, demo=demo)
        )

    @application.post("/api/v1/checkin")
    def post_checkin(
        payload: CheckInRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        try:
            reply = service.personal_checkin(
                user_message=payload.message,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
                remember=payload.remember,
                history=[turn.model_dump() for turn in payload.history],
            )
        except AllProvidersExhaustedError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return _serialize_reply(reply)

    @application.post("/api/v1/checkin/stream")
    def stream_checkin(
        payload: CheckInRequest,
        service: CompanionService = Depends(get_service),
    ) -> StreamingResponse:
        return _sse_streaming_response(
            service.stream_personal_checkin(
                user_message=payload.message,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
                remember=payload.remember,
                history=[turn.model_dump() for turn in payload.history],
            )
        )

    @application.post("/api/v1/examen")
    def post_examen(
        payload: ExamenRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        if not any(
            part.strip() for part in (payload.gratitude, payload.consolation, payload.desolation)
        ):
            raise HTTPException(
                status_code=422,
                detail="Provide at least one Examen reflection note (gratitude, consolation, or desolation).",
            )
        try:
            reply = service.evening_examen(
                gratitude=payload.gratitude,
                consolation=payload.consolation,
                desolation=payload.desolation,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
                remember=payload.remember,
            )
        except AllProvidersExhaustedError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return _serialize_reply(reply)

    @application.post("/api/v1/examen/stream")
    def stream_examen(
        payload: ExamenRequest,
        service: CompanionService = Depends(get_service),
    ) -> StreamingResponse:
        if not any(
            part.strip() for part in (payload.gratitude, payload.consolation, payload.desolation)
        ):
            raise HTTPException(
                status_code=422,
                detail="Provide at least one Examen reflection note (gratitude, consolation, or desolation).",
            )
        return _sse_streaming_response(
            service.stream_evening_examen(
                gratitude=payload.gratitude,
                consolation=payload.consolation,
                desolation=payload.desolation,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
                remember=payload.remember,
            )
        )

    @application.post("/api/v1/confession-prep")
    def post_confession_prep(
        payload: ConfessionPrepRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        try:
            reply = service.confession_prep(
                focus_area=payload.focus_area,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
            )
        except AllProvidersExhaustedError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return _serialize_reply(reply)

    @application.post("/api/v1/confession-prep/stream")
    def stream_confession_prep(
        payload: ConfessionPrepRequest,
        service: CompanionService = Depends(get_service),
    ) -> StreamingResponse:
        return _sse_streaming_response(
            service.stream_confession_prep(
                focus_area=payload.focus_area,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
            )
        )

    @application.get("/api/v1/confession/examination")
    def get_examination_of_conscience() -> dict[str, Any]:
        return examination_of_conscience().to_dict()

    @application.get("/api/v1/intentions")
    def list_prayer_intentions(
        status: str | None = Query(default=None, pattern="^(open|answered)$"),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        intentions = service.journal.list_intentions(status=status)
        return {
            "total": len(intentions),
            "intentions": [asdict(intention) for intention in intentions],
        }

    @application.post("/api/v1/intentions")
    def create_prayer_intention(
        payload: IntentionCreateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        intention = service.journal.add_intention(text=payload.text, note=payload.note)
        return asdict(intention)

    @application.patch("/api/v1/intentions/{intention_id}")
    def update_prayer_intention(
        intention_id: int,
        payload: IntentionUpdateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        updated = service.journal.update_intention(
            intention_id,
            status=payload.status,
            note=payload.note,
        )
        if updated is None:
            raise HTTPException(status_code=404, detail=f"Prayer intention {intention_id} not found.")
        return asdict(updated)

    @application.delete("/api/v1/intentions/{intention_id}")
    def delete_prayer_intention(
        intention_id: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        if not service.journal.delete_intention(intention_id):
            raise HTTPException(status_code=404, detail=f"Prayer intention {intention_id} not found.")
        return {"status": "deleted", "id": intention_id}

    @application.get("/api/v1/novenas/templates")
    def get_novena_templates() -> dict[str, Any]:
        templates = novena_templates()
        return {"total": len(templates), "templates": [t.to_dict() for t in templates]}

    @application.get("/api/v1/novenas")
    def list_novenas(
        status: str | None = Query(default=None, pattern="^(active|completed)$"),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        novenas = service.journal.list_novenas(status=status)
        return {
            "total": len(novenas),
            "novenas": [{**asdict(n), "total_days": n.total_days} for n in novenas],
        }

    @application.post("/api/v1/novenas")
    def create_novena(
        payload: NovenaCreateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        novena = service.journal.add_novena(
            title=payload.title,
            intention=payload.intention,
            prayer=payload.prayer,
            daily_intentions=payload.daily_intentions,
        )
        return {**asdict(novena), "total_days": novena.total_days}

    @application.post("/api/v1/novenas/{novena_id}/pray")
    def pray_novena_day(
        novena_id: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        updated = service.journal.pray_novena(novena_id)
        if updated is None:
            raise HTTPException(status_code=404, detail=f"Novena {novena_id} not found.")
        return {**asdict(updated), "total_days": updated.total_days}

    @application.delete("/api/v1/novenas/{novena_id}")
    def delete_novena(
        novena_id: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        if not service.journal.delete_novena(novena_id):
            raise HTTPException(status_code=404, detail=f"Novena {novena_id} not found.")
        return {"status": "deleted", "id": novena_id}

    @application.get("/api/v1/memory")
    def get_season_memory(
        season: str | None = Query(default=None),
        q: str | None = Query(default=None, max_length=200),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        summary = service.get_memory_summary(season=season, query=q)
        return {
            "total_entries": summary.total_entries,
            "season": summary.season,
            "distinct_days": summary.distinct_days,
            "last_entry_date": summary.last_entry_date,
            "top_themes": [
                {"theme": theme, "count": count} for theme, count in summary.top_themes
            ],
            "recent_entries": [asdict(entry) for entry in summary.recent_entries],
        }

    @application.delete("/api/v1/memory")
    def delete_season_memory(
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        deleted = service.clear_memory()
        return {"status": "cleared", "deleted_entries": deleted}

    @application.get("/api/v1/memory/export")
    def export_season_memory(
        service: CompanionService = Depends(get_service),
    ) -> JSONResponse:
        entries = service.export_memory_entries()
        payload = {
            "exported_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "total_entries": len(entries),
            "entries": [asdict(entry) for entry in entries],
        }
        return JSONResponse(
            content=payload,
            headers={"Content-Disposition": 'attachment; filename="cor_ad_cor_journal.json"'},
        )

    @application.post("/api/v1/memory/import")
    def import_season_memory(
        payload: dict[str, Any],
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        raw_entries = payload.get("entries")
        if not isinstance(raw_entries, list):
            raise HTTPException(status_code=422, detail="Expected JSON object with an 'entries' list.")
        imported = 0
        for item in raw_entries[:500]:
            if not isinstance(item, dict):
                continue
            entry_type = item.get("entry_type", "checkin")
            if entry_type not in ("checkin", "examen"):
                entry_type = "checkin"
            service.journal.add_entry(
                liturgical_date=str(item.get("liturgical_date") or dt.date.today().isoformat()),
                season=str(item.get("season") or "Ordinary Time"),
                entry_type=entry_type,
                user_note=str(item.get("user_note") or ""),
                consolation=str(item.get("consolation") or ""),
                desolation=str(item.get("desolation") or ""),
                ccc_citations=list(item.get("ccc_citations") or []),
            )
            imported += 1
        return {"status": "imported", "imported_entries": imported}

    @application.get("/api/v1/data/export")
    def export_all_local_data(
        service: CompanionService = Depends(get_service),
    ) -> JSONResponse:
        payload = {
            "exported_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "app_version": __version__,
            "journal_entries": [
                asdict(entry) for entry in service.journal.list_entries(limit=1000)
            ],
            "bookmarks": [asdict(b) for b in service.journal.list_bookmarks(limit=1000)],
            "intentions": [
                asdict(intention) for intention in service.journal.list_intentions(limit=1000)
            ],
            "novenas": [
                {**asdict(novena), "total_days": novena.total_days}
                for novena in service.journal.list_novenas(limit=1000)
            ],
            "prayer_journal": [
                asdict(entry) for entry in service.journal.list_prayer_entries(limit=1000)
            ],
            "custom_prayers": [
                asdict(prayer) for prayer in service.journal.list_custom_prayers(limit=1000)
            ],
        }
        return JSONResponse(
            content=payload,
            headers={"Content-Disposition": 'attachment; filename="cor_ad_cor_full_backup.json"'},
        )

    @application.get("/api/v1/data/summary")
    def get_local_data_summary(
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        journal = service.journal
        counts = {
            "reflections": len(journal.list_entries(limit=1000)),
            "bookmarks": len(journal.list_bookmarks(limit=1000)),
            "intentions": len(journal.list_intentions(limit=1000)),
            "novenas": len(journal.list_novenas(limit=1000)),
            "prayer_journal": len(journal.list_prayer_entries(limit=1000)),
            "custom_prayers": len(journal.list_custom_prayers(limit=1000)),
        }
        with journal._connection() as conn:
            counts["reading_plan_days"] = int(
                conn.execute("SELECT COUNT(*) AS n FROM reading_plan_progress").fetchone()["n"]
            )
            counts["prayer_rule_days"] = int(
                conn.execute("SELECT COUNT(DISTINCT date) AS n FROM prayer_rule_progress").fetchone()["n"]
            )
        return {"total": sum(counts.values()), "counts": counts, "storage": "local SQLite"}

    @application.delete("/api/v1/data")
    def wipe_all_personal_data(
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        """Delete every locally stored personal record across all tables."""
        journal = service.journal
        with journal._connection() as conn:
            deleted: dict[str, int] = {}
            tables = (
                "journal_entries",
                "bookmarks",
                "prayer_intentions",
                "novenas",
                "prayer_journal",
                "custom_prayers",
                "reading_plan_progress",
                "prayer_rule_progress",
                "prayer_rule_settings",
            )
            for table in tables:
                cursor = conn.execute(f"DELETE FROM {table}")  # noqa: S608 - fixed literal tuple above
                deleted[table] = int(cursor.rowcount or 0)
            conn.commit()
        return {"status": "wiped", "deleted": deleted}

    @application.post("/api/v1/data/import")
    def import_all_local_data(
        payload: dict[str, Any],
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        sections = {
            "journal_entries": payload.get("journal_entries") or [],
            "bookmarks": payload.get("bookmarks") or [],
            "intentions": payload.get("intentions") or [],
            "novenas": payload.get("novenas") or [],
            "prayer_journal": payload.get("prayer_journal") or [],
            "custom_prayers": payload.get("custom_prayers") or [],
        }
        for name, value in sections.items():
            if not isinstance(value, list):
                raise HTTPException(status_code=422, detail=f"'{name}' must be a list.")

        imported = dict.fromkeys(sections, 0)

        existing_entries = {
            (e.liturgical_date, e.entry_type, e.user_note, e.consolation, e.desolation)
            for e in service.journal.list_entries(limit=1000)
        }
        for item in sections["journal_entries"][:1000]:
            if not isinstance(item, dict):
                continue
            raw_type = str(item.get("entry_type") or "checkin")
            entry_type: Literal["checkin", "examen"] = (
                "examen" if raw_type == "examen" else "checkin"
            )
            key = (
                str(item.get("liturgical_date") or dt.date.today().isoformat()),
                entry_type,
                str(item.get("user_note") or ""),
                str(item.get("consolation") or ""),
                str(item.get("desolation") or ""),
            )
            if key in existing_entries:
                continue
            service.journal.add_entry(
                liturgical_date=key[0],
                season=str(item.get("season") or "Ordinary Time"),
                entry_type=key[1],
                user_note=key[2],
                consolation=key[3],
                desolation=key[4],
                ccc_citations=[
                    str(c) for c in (item.get("ccc_citations") or []) if str(c).strip()
                ],
            )
            existing_entries.add(key)
            imported["journal_entries"] += 1

        existing_bookmarks = {
            (b.liturgical_date, b.title, b.content)
            for b in service.journal.list_bookmarks(limit=1000)
        }
        for item in sections["bookmarks"][:1000]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            content = str(item.get("content") or "").strip()
            bookmark_key = (
                str(item.get("liturgical_date") or dt.date.today().isoformat()),
                title,
                content,
            )
            if not title or not content or bookmark_key in existing_bookmarks:
                continue
            service.journal.add_bookmark(
                liturgical_date=bookmark_key[0],
                category=str(item.get("category") or "reflection")[:40],
                title=title[:200],
                content=content[:12000],
                ccc_citations=[
                    str(c) for c in (item.get("ccc_citations") or []) if str(c).strip()
                ],
            )
            existing_bookmarks.add(bookmark_key)
            imported["bookmarks"] += 1

        existing_intentions = {
            intention.text for intention in service.journal.list_intentions(limit=1000)
        }
        for item in sections["intentions"][:1000]:
            if not isinstance(item, dict):
                continue
            text = str(item.get("text") or "").strip()
            if not text or text in existing_intentions:
                continue
            intention = service.journal.add_intention(
                text=text,
                note=str(item.get("note") or ""),
            )
            if str(item.get("status")) == "answered":
                service.journal.update_intention(intention.id, status="answered")
            existing_intentions.add(text)
            imported["intentions"] += 1

        existing_novenas = {
            (novena.title, novena.started_on)
            for novena in service.journal.list_novenas(limit=1000)
        }
        for item in sections["novenas"][:1000]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            started = str(item.get("started_on") or dt.date.today().isoformat())
            if not title or (title, started) in existing_novenas:
                continue
            try:
                days_completed = int(item.get("days_completed") or 0)
            except (TypeError, ValueError):
                days_completed = 0
            service.journal.add_novena(
                title=title,
                intention=str(item.get("intention") or ""),
                prayer=str(item.get("prayer") or ""),
                daily_intentions=[
                    str(x) for x in (item.get("daily_intentions") or []) if str(x).strip()
                ],
                started_on=started,
                days_completed=days_completed,
                last_prayed_on=str(item.get("last_prayed_on") or ""),
                status=str(item.get("status") or "active"),
            )
            existing_novenas.add((title, started))
            imported["novenas"] += 1

        existing_prayer_entries = {
            (e.date, e.title, e.text) for e in service.journal.list_prayer_entries(limit=1000)
        }
        for item in sections["prayer_journal"][:1000]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            text = str(item.get("text") or "").strip()
            entry_date = str(item.get("date") or dt.date.today().isoformat())
            prayer_key = (entry_date, title, text)
            if not title or not text or prayer_key in existing_prayer_entries:
                continue
            service.journal.add_prayer_entry(
                title=title,
                text=text,
                category=str(item.get("category") or "gratitude"),
                date=entry_date,
                is_answered=bool(item.get("is_answered")),
            )
            existing_prayer_entries.add(prayer_key)
            imported["prayer_journal"] += 1

        existing_custom_prayers = {
            (p.title, p.text) for p in service.journal.list_custom_prayers(limit=1000)
        }
        for item in sections["custom_prayers"][:1000]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            text = str(item.get("text") or "").strip()
            if not title or not text or (title, text) in existing_custom_prayers:
                continue
            service.journal.add_custom_prayer(
                title=title,
                text=text,
                latin_text=str(item.get("latin_text") or ""),
            )
            existing_custom_prayers.add((title, text))
            imported["custom_prayers"] += 1

        return {"status": "imported", "imported": imported}

    @application.patch("/api/v1/memory/{entry_id}")
    def update_memory_entry(
        entry_id: int,
        payload: JournalEntryUpdateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        updated = service.journal.update_entry(
            entry_id,
            user_note=payload.user_note,
            consolation=payload.consolation,
            desolation=payload.desolation,
        )
        if updated is None:
            raise HTTPException(status_code=404, detail=f"Memory entry {entry_id} not found.")
        return asdict(updated)

    @application.get("/api/v1/rhythm")
    def get_prayer_rhythm(
        days: int = Query(default=14, ge=7, le=60),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        return build_prayer_rhythm(service.journal, days=days).to_dict()

    @application.get("/api/v1/search")
    def search_personal(
        q: str = Query(..., min_length=2, max_length=120),
        limit: int = Query(default=40, ge=1, le=100),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        results = search_personal_data(service.journal, q, limit=limit)
        return {"query": q, "total": len(results), "results": [r.to_dict() for r in results]}

    @application.get("/api/v1/prayer-rule")
    def get_prayer_rule(
        date: dt.date | None = Query(default=None),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        return load_prayer_rule(service.journal, target_date=date).to_dict()

    @application.put("/api/v1/prayer-rule")
    def update_prayer_rule(
        payload: PrayerRuleUpdateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        target = payload.date or dt.date.today()
        key = target.isoformat()
        if payload.practices is not None:
            cleaned = [p.strip()[:80] for p in payload.practices if p.strip()][:8]
            practices = cleaned or list(DEFAULT_PRACTICES)
            service.journal.set_prayer_rule_practices(practices)
        if payload.practice:
            service.journal.set_prayer_rule_practice(key, payload.practice, payload.completed)
        return load_prayer_rule(service.journal, target_date=target).to_dict()

    @application.get("/api/v1/review")
    def get_annual_review(
        year: int | None = Query(default=None, ge=1970, le=2100),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        return build_annual_review(service.journal, year or dt.date.today().year)

    @application.get("/api/v1/streaks")
    def get_prayer_streaks(
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        return build_streak_status(service.journal).to_dict()

    @application.get("/api/v1/prayer-journal")
    def list_prayer_journal(
        category: str | None = Query(default=None, max_length=32),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        entries = service.journal.list_prayer_entries(category=category)
        return {"total": len(entries), "entries": [asdict(entry) for entry in entries]}

    @application.post("/api/v1/prayer-journal")
    def create_prayer_journal_entry(
        payload: PrayerJournalEntryCreateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        try:
            entry = service.journal.add_prayer_entry(
                title=payload.title,
                text=payload.text,
                category=payload.category,
                date=payload.date.isoformat() if payload.date else None,
                is_answered=payload.is_answered,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return asdict(entry)

    @application.delete("/api/v1/prayer-journal/{entry_id}")
    def delete_prayer_journal_entry(
        entry_id: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        if not service.journal.delete_prayer_entry(entry_id):
            raise HTTPException(status_code=404, detail=f"Prayer journal entry {entry_id} not found.")
        return {"status": "deleted", "id": entry_id}

    @application.delete("/api/v1/memory/{entry_id}")
    def delete_memory_entry(
        entry_id: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        if not service.journal.delete_entry(entry_id):
            raise HTTPException(status_code=404, detail=f"Memory entry {entry_id} not found.")
        return {"status": "deleted", "id": entry_id}

    @application.get("/api/v1/bookmarks/export")
    def export_saved_bookmarks(
        service: CompanionService = Depends(get_service),
    ) -> JSONResponse:
        bookmarks = service.journal.list_bookmarks(limit=1000)
        payload = {
            "exported_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "total_bookmarks": len(bookmarks),
            "bookmarks": [asdict(b) for b in bookmarks],
        }
        return JSONResponse(
            content=payload,
            headers={"Content-Disposition": 'attachment; filename="cor_ad_cor_bookmarks.json"'},
        )

    @application.post("/api/v1/bookmarks/import")
    def import_saved_bookmarks(
        payload: dict[str, Any],
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        raw_bookmarks = payload.get("bookmarks")
        if not isinstance(raw_bookmarks, list):
            raise HTTPException(
                status_code=422,
                detail="Expected JSON object with a 'bookmarks' list.",
            )
        imported = 0
        for item in raw_bookmarks[:500]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            content = str(item.get("content") or "").strip()
            if not title or not content:
                continue
            service.journal.add_bookmark(
                liturgical_date=str(item.get("liturgical_date") or dt.date.today().isoformat()),
                category=str(item.get("category") or "reflection")[:40],
                title=title[:200],
                content=content[:12000],
                ccc_citations=[
                    str(c) for c in (item.get("ccc_citations") or []) if str(c).strip()
                ],
            )
            imported += 1
        return {"status": "imported", "imported_bookmarks": imported}

    @application.get("/api/v1/bookmarks")
    def list_saved_bookmarks(
        q: str | None = Query(default=None, max_length=200),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        bookmarks = service.journal.list_bookmarks(query=q)
        return {
            "total": len(bookmarks),
            "bookmarks": [asdict(b) for b in bookmarks],
        }

    @application.post("/api/v1/bookmarks")
    def create_saved_bookmark(
        payload: BookmarkCreateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        entry = service.journal.add_bookmark(
            liturgical_date=payload.liturgical_date,
            category=payload.category,
            title=payload.title,
            content=payload.content,
            ccc_citations=payload.ccc_citations,
        )
        return asdict(entry)

    @application.delete("/api/v1/bookmarks/{bookmark_id}")
    def delete_saved_bookmark(
        bookmark_id: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        removed = service.journal.delete_bookmark(bookmark_id)
        if not removed:
            raise HTTPException(status_code=404, detail=f"Bookmark {bookmark_id} not found.")
        return {"status": "deleted", "id": bookmark_id}

    @application.post("/api/v1/lectio")
    def post_lectio_divina(
        payload: LectioRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        try:
            reply = service.lectio_divina(
                selected_phrase=payload.selected_phrase,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
            )
        except AllProvidersExhaustedError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return _serialize_reply(reply)

    @application.post("/api/v1/lectio/stream")
    def stream_lectio(
        payload: LectioRequest,
        service: CompanionService = Depends(get_service),
    ) -> StreamingResponse:
        return _sse_streaming_response(
            service.stream_lectio_divina(
                selected_phrase=payload.selected_phrase,
                target_date=payload.date,
                offline=payload.offline,
                demo=payload.demo,
            )
        )

    @application.get("/api/v1/ccc/plan")
    def get_ccc_reading_plan(
        date: dt.date | None = Query(default=None),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        day = build_ccc_plan_day(service.ccc_index, service.journal, date or dt.date.today())
        return day.to_dict()

    @application.put("/api/v1/ccc/plan")
    def update_ccc_reading_plan(
        payload: ReadingPlanUpdateRequest,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        target = payload.date or dt.date.today()
        service.journal.set_plan_day(PLAN_NAME, target.isoformat(), payload.completed)
        day = build_ccc_plan_day(service.ccc_index, service.journal, target)
        return day.to_dict()

    @application.get("/api/v1/ccc/search")
    def search_ccc(
        q: str = Query(..., min_length=2),
        k: int = Query(default=3, ge=1, le=10),
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        hits = service.ccc_index.search(q, k=k)
        return {
            "query": q,
            "results": _serialize_ccc_hits(hits),
        }

    @application.get("/api/v1/ccc/{paragraph}")
    def get_ccc_paragraph(
        paragraph: int,
        service: CompanionService = Depends(get_service),
    ) -> dict[str, Any]:
        hit = service.ccc_index.get_by_paragraph(paragraph)
        if hit is None:
            raise HTTPException(status_code=404, detail=f"CCC §{paragraph} not found in current index.")
        return _serialize_ccc_hits([hit])[0]

    @application.post("/api/v1/audio/script")
    def build_audio_script(payload: AudioVoiceNoteRequest) -> dict[str, Any]:
        spoken = prepare_spoken_script(payload.text)
        return {
            "spoken_script": spoken,
            "estimated_seconds": estimate_duration_seconds(spoken),
        }

    @application.post("/api/v1/audio/voice-note")
    async def synthesize_voice_note(
        payload: AudioVoiceNoteRequest,
        synthesizer: VoiceNoteSynthesizer = Depends(get_synthesizer),
    ) -> FileResponse:
        try:
            mp3_path, _ = await synthesizer.synthesize_mp3(payload.text, voice=payload.voice)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return FileResponse(
            path=mp3_path,
            media_type="audio/mpeg",
            filename="cor_ad_cor_voice_note.mp3",
        )

    @application.post("/api/v1/telegram/webhook")
    async def telegram_webhook(
        update: dict[str, Any],
        send: bool = Query(default=True),
        x_telegram_bot_api_secret_token: str | None = Header(default=None),
        service: CompanionService = Depends(get_service),
        synthesizer: VoiceNoteSynthesizer = Depends(get_synthesizer),
    ) -> dict[str, Any]:
        expected_secret = service.settings.telegram_webhook_secret.strip()
        provided_secret = x_telegram_bot_api_secret_token or ""
        if expected_secret and not secrets.compare_digest(provided_secret, expected_secret):
            raise HTTPException(status_code=403, detail="Invalid Telegram webhook secret token.")

        bot = TelegramCompanionBot(
            bot_token=service.settings.telegram_bot_token,
            service=service,
            synthesizer=synthesizer,
            offline=False,
        )
        action = await bot.handle_update(update)
        if action is None:
            return {"status": "ignored"}

        dispatched = False
        if send and bot.bot_token:
            await bot.send_action(action)
            dispatched = True

        return {
            "status": "ok",
            "dispatched": dispatched,
            "chat_id": action.chat_id,
            "has_audio": action.audio_path is not None,
            "reply_preview": action.text[:240],
        }

    return application


app = create_app()
