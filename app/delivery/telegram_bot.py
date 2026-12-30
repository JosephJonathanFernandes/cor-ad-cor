"""Telegram Bot adapter for Cor ad Cor (supports long-polling, webhooks, and daily digests)."""

from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from app.data_sources.calendar_view import search_liturgical_year
from app.data_sources.devotions import holy_hour, way_of_the_cross
from app.data_sources.hours import get_prayer_for_hour
from app.data_sources.litanies import Litany, find_litany, get_litanies
from app.data_sources.prayers import list_prayers
from app.data_sources.rosary import get_rosary_for_date
from app.data_sources.scripture import lookup_passage
from app.delivery.audio import VoiceNoteSynthesizer
from app.services.ccc_plan import CccPlanDay, build_ccc_plan_day
from app.services.companion import CompanionService
from app.services.review import build_annual_review

logger = logging.getLogger(__name__)

TELEGRAM_MAX_MESSAGE_LEN = 4000

WELCOME_MESSAGE = (
    "Peace be with you. Welcome to Cor ad Cor — your Catholic daily liturgical & spiritual companion.\n\n"
    "Commands:\n"
    "• /today — 5 Minutes Before Mass (today's readings, hidden thread, Saint & CCC)\n"
    "• /voice — Calm spoken MP3 voice-note of today's reflection\n"
    "• /examen gratitude | consolation | desolation — 3-Minute Evening Ignatian Examen\n"
    "• /confession [optional focus] — Gentle Examination of Conscience & Confession prep\n"
    "• /rosary — Today's 5 Rosary Mysteries with Fruits & CCC anchors\n"
    "• /angelus — The Angelus (or Regina Caeli in Easter) & Gospel Canticle for this hour\n"
    "• /prayer [morning|evening|trust|confession|eucharist] — Classic Catholic prayers\n"
    "• /ccc <topic> — Search the Catechism of the Catholic Church\n"
    "• /bible <reference> — Read any Scripture passage (e.g., /bible John 3:16)\n"
    "• /plan — Today's Catechism-in-a-Year reading\n"
    "• /stations or /holyhour — Walk the Cross or adore the Blessed Sacrament\n"
    "• /litany <name> or /novena — Litanies and your active novenas\n"
    "• /saints <name> — Find a saint or feast in this year's calendar\n"
    "• /intend <who or what> — Save a prayer intention\n"
    "• /intentions — Review your prayer intentions\n"
    "• /grace <title | note> — Record an answered prayer or grace\n"
    "• /graces — Reread your recent graces\n"
    "• /review — A gratitude-filled look back at this year\n"
    "• /wipe — Clear your saved local season memory (Clean Slate)\n\n"
    "Or simply send any honest sentence about what you're carrying today to bring it alongside today's Mass readings.\n\n"
    "(Pastoral boundary: Cor ad Cor is a prayerful companion, not a substitute for therapy or Confession with a priest.)"
)


def format_stations() -> str:
    """Render the Way of the Cross as plain text for Telegram."""
    way = way_of_the_cross()
    lines = [way.title, "", way.opening, ""]
    for station in way.stations:
        lines.append(f"{station.number}. {station.title} ({station.scripture})")
        lines.append(station.meditation)
        lines.append(f"Prayer: {station.prayer}")
        lines.append("")
    lines.append(way.closing)
    return "\n".join(lines).strip()


def format_holy_hour() -> str:
    """Render the Eucharistic Holy Hour as plain text for Telegram."""
    hour = holy_hour()
    lines = [hour.title, "", "OPENING HYMN", hour.opening_hymn, "", hour.exposition_prayer, ""]
    for meditation in hour.meditations:
        lines.append(f"• {meditation.title} ({meditation.scripture})")
        lines.append(meditation.reflection)
        lines.append("")
    lines.extend(
        [
            "SILENCE",
            hour.silence_guidance,
            "",
            "CLOSING HYMN",
            hour.closing_hymn,
            "",
            hour.benediction_prayer,
        ]
    )
    return "\n".join(lines).strip()


def format_litany(litany: Litany) -> str:
    """Render a litany with its response for Telegram."""
    lines = [litany.title, "", *litany.opening, ""]
    for invocation in litany.invocations:
        lines.append(f"{invocation}{f' {litany.response}.' if litany.response else ''}")
    if litany.closing:
        lines.extend(["", litany.closing])
    return "\n".join(lines).strip()


def format_ccc_plan(day: CccPlanDay) -> str:
    """Render a Catechism-in-a-Year day for Telegram."""
    status = " • today complete" if day.completed else ""
    lines = [
        f"Catechism in a Year — Day {day.day_number} of {day.total_days}",
        f"CCC §{day.start_paragraph}–{day.end_paragraph}",
        f"Progress: {day.completed_days}/{day.total_days} days{status}",
        "",
    ]
    for hit in day.paragraphs[:8]:
        lines.append(f"[{hit.citation}] {hit.section}")
        lines.append(hit.text)
        lines.append("")
    if len(day.paragraphs) > 8:
        lines.append(f"(+{len(day.paragraphs) - 8} more paragraphs in the app)")
    return "\n".join(lines).strip()


def split_telegram_text(text: str, max_len: int = TELEGRAM_MAX_MESSAGE_LEN) -> list[str]:
    """Split long reflections cleanly on paragraph boundaries for Telegram's 4096-char limit."""
    cleaned = text.strip()
    if len(cleaned) <= max_len:
        return [cleaned] if cleaned else []

    chunks: list[str] = []
    current = ""
    for para in cleaned.split("\n\n"):
        candidate = f"{current}\n\n{para}".strip() if current else para
        if len(candidate) <= max_len:
            current = candidate
        else:
            if current:
                chunks.append(current)
            if len(para) <= max_len:
                current = para
            else:
                # Hard-wrap oversized single paragraphs
                for idx in range(0, len(para), max_len):
                    chunks.append(para[idx : idx + max_len])
                current = ""
    if current:
        chunks.append(current)
    return chunks


@dataclass(frozen=True)
class BotAction:
    """Normalized reply produced by handling one Telegram update."""

    chat_id: int | str
    text: str
    audio_path: Path | None = None
    audio_title: str = "Cor ad Cor Daily Reflection"


class TelegramCompanionBot:
    """Processes Telegram updates and dispatches replies via the Telegram Bot HTTP API."""

    def __init__(
        self,
        *,
        bot_token: str,
        service: CompanionService,
        synthesizer: VoiceNoteSynthesizer | None = None,
        offline: bool = False,
        demo_fallback: bool = True,
    ) -> None:
        self.bot_token = bot_token.strip()
        self.service = service
        self.synthesizer = synthesizer
        self.offline = offline
        self.demo_fallback = demo_fallback

    @property
    def api_base(self) -> str:
        return f"https://api.telegram.org/bot{self.bot_token}"

    def _use_demo(self) -> bool:
        has_keys = bool(
            self.service.settings.get_groq_keys()
            or self.service.settings.gemini_api_key.strip()
        )
        return (not has_keys) and self.demo_fallback

    async def handle_update(self, update: dict[str, Any]) -> BotAction | None:
        """Route one Telegram Update payload into a BotAction."""
        message = update.get("message") or update.get("edited_message")
        if not isinstance(message, dict):
            return None

        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        raw_text = str(message.get("text") or "").strip()
        if chat_id is None or not raw_text:
            return None

        lower = raw_text.lower()
        use_demo = self._use_demo()

        if lower.startswith(("/start", "/help")):
            return BotAction(chat_id=chat_id, text=WELCOME_MESSAGE)

        if lower.startswith(("/today", "/mass")):
            reply = self.service.daily_briefing(offline=self.offline, demo=use_demo)
            header = f"{reply.liturgy.date} — {reply.liturgy.celebration_title} ({reply.liturgy.season})\n\n"
            return BotAction(chat_id=chat_id, text=header + reply.reflection)

        if lower.startswith("/voice"):
            reply = self.service.daily_briefing(offline=self.offline, demo=use_demo)
            if self.synthesizer is None:
                return BotAction(
                    chat_id=chat_id,
                    text="Voice synthesizer is not configured on this server.",
                )
            mp3_path, _ = await self.synthesizer.synthesize_mp3(reply.reflection)
            return BotAction(
                chat_id=chat_id,
                text=f"Daily Voice-Note — {reply.liturgy.celebration_title} ({reply.liturgy.date})",
                audio_path=mp3_path,
                audio_title=f"Cor ad Cor — {reply.liturgy.date}",
            )

        if lower.startswith("/examen"):
            body = raw_text[len("/examen") :].strip()
            if not body:
                return BotAction(
                    chat_id=chat_id,
                    text=(
                        "To pray the 3-Minute Evening Examen, reply with:\n"
                        "/examen gratitude | consolation | desolation\n\n"
                        "Example:\n"
                        "/examen Quiet morning coffee | Patience at work | Snapped in evening traffic"
                    ),
                )
            parts = [p.strip() for p in body.split("|")]
            gratitude = parts[0] if len(parts) >= 1 else ""
            consolation = parts[1] if len(parts) >= 2 else ""
            desolation = parts[2] if len(parts) >= 3 else (body if len(parts) == 1 else "")
            reply = self.service.evening_examen(
                gratitude=gratitude,
                consolation=consolation,
                desolation=desolation,
                offline=self.offline,
                demo=use_demo,
                remember=True,
            )
            return BotAction(chat_id=chat_id, text=reply.reflection)

        if lower.startswith("/confession"):
            focus = raw_text[len("/confession") :].strip()
            reply = self.service.confession_prep(
                focus_area=focus,
                offline=self.offline,
                demo=use_demo,
            )
            return BotAction(chat_id=chat_id, text=reply.reflection)

        if lower.startswith("/rosary"):
            rosary = get_rosary_for_date()
            lines = [f"{rosary.weekday} — {rosary.mystery_set} ({rosary.date})"]
            for m in rosary.mysteries:
                lines.append(
                    f"\n{m.number}. {m.title} ({m.scripture}) — Fruit: {m.fruit} [CCC §{m.ccc_paragraph}]\n"
                    f"   {m.intention}"
                )
            return BotAction(chat_id=chat_id, text="\n".join(lines))

        if lower.startswith("/angelus"):
            day = self.service.get_day(offline=self.offline)
            hp = get_prayer_for_hour(dt.datetime.now().hour, season=day.season)
            return BotAction(
                chat_id=chat_id,
                text=(
                    f"{hp.label} — {hp.marian_devotion_title}\n\n"
                    f"{hp.marian_devotion_text}\n\n"
                    f"— {hp.canticle_title} ({hp.canticle_citation}) —\n{hp.canticle_text}"
                ),
            )

        if lower.startswith("/prayer"):
            moment = raw_text[len("/prayer") :].strip() or None
            prayers = list_prayers(moment=moment)
            chosen = prayers[0]
            return BotAction(
                chat_id=chat_id,
                text=f"{chosen.title} ({chosen.attribution})\n\n{chosen.text}",
            )

        if lower.startswith("/ccc"):
            query = raw_text[len("/ccc") :].strip()
            if len(query) < 2:
                return BotAction(chat_id=chat_id, text="Usage: /ccc <theme> (e.g., /ccc dryness in prayer)")
            hits = self.service.ccc_index.search(query, k=3)
            if not hits:
                return BotAction(chat_id=chat_id, text="No Catechism paragraphs matched that search.")
            lines = [f"Catechism matches for '{query}':"]
            for h in hits:
                lines.append(f"\n[{h.citation}] {h.section}\n{h.text}")
            return BotAction(chat_id=chat_id, text="\n".join(lines))

        if lower.startswith("/bible"):
            reference = raw_text[len("/bible") :].strip()
            if len(reference) < 2:
                return BotAction(chat_id=chat_id, text="Usage: /bible John 3:16")
            try:
                passage = lookup_passage(
                    reference,
                    cache_dir=self.service.settings.scripture_cache_dir,
                    offline=self.offline,
                )
            except (ValueError, RuntimeError) as exc:
                return BotAction(chat_id=chat_id, text=str(exc))
            return BotAction(
                chat_id=chat_id,
                text=f"{passage.reference} ({passage.translation})\n\n{passage.text}",
            )

        if lower.startswith("/plan"):
            plan_day = build_ccc_plan_day(
                self.service.ccc_index,
                self.service.journal,
                dt.date.today(),
            )
            return BotAction(chat_id=chat_id, text=format_ccc_plan(plan_day))

        if lower.startswith("/stations"):
            return BotAction(chat_id=chat_id, text=format_stations())

        if lower.startswith("/holyhour"):
            return BotAction(chat_id=chat_id, text=format_holy_hour())

        if lower.startswith("/saints"):
            query = raw_text[len("/saints") :].strip()
            if len(query) < 2:
                return BotAction(chat_id=chat_id, text="Usage: /saints Agnes")
            results = search_liturgical_year(
                query,
                year=dt.date.today().year,
                cache_dir=self.service.settings.data_dir / "cache",
                offline=self.offline,
            )
            if not results:
                return BotAction(
                    chat_id=chat_id,
                    text=f"No celebrations matched '{query}' this year.",
                )
            lines = [f"Saints & feasts matching '{query}':"]
            for item in results[:12]:
                lines.append(f"• {item['date']} — {item['title']} ({item['rank']})")
            return BotAction(chat_id=chat_id, text="\n".join(lines))

        if lower.startswith("/litany"):
            slug = raw_text[len("/litany") :].strip()
            litany = find_litany(slug) if slug else None
            if litany is None:
                available = ", ".join(item.slug for item in get_litanies())
                return BotAction(
                    chat_id=chat_id,
                    text=f"Available litanies: {available}\nUsage: /litany loreto",
                )
            return BotAction(chat_id=chat_id, text=format_litany(litany))

        if lower.startswith("/novena"):
            novenas = self.service.journal.list_novenas(status="active", limit=10)
            if not novenas:
                return BotAction(
                    chat_id=chat_id,
                    text="No active novenas. Start one in the app's Devotions tab.",
                )
            lines = ["Active novenas:"]
            for novena in novenas:
                focus = (
                    novena.daily_intentions[novena.days_completed]
                    if novena.days_completed < len(novena.daily_intentions)
                    else ""
                )
                lines.append(f"\n• {novena.title} — Day {novena.days_completed}/9")
                if novena.intention:
                    lines.append(f"  Intention: {novena.intention}")
                if focus:
                    lines.append(f"  Today: {focus}")
            return BotAction(chat_id=chat_id, text="\n".join(lines))

        if lower.startswith("/intentions"):
            intentions = self.service.journal.list_intentions(limit=10)
            if not intentions:
                return BotAction(
                    chat_id=chat_id,
                    text=(
                        "No prayer intentions saved yet.\n"
                        "Add one with:\n/intend For my grandmother's health"
                    ),
                )
            lines = ["Your prayer intentions:"]
            for intention in intentions:
                mark = "✓" if intention.status == "answered" else "•"
                lines.append(f"\n{mark} [{intention.id}] {intention.text}")
                if intention.note:
                    lines.append(f"    {intention.note}")
            return BotAction(chat_id=chat_id, text="\n".join(lines))

        if lower.startswith("/review"):
            report = build_annual_review(self.service.journal, dt.date.today().year)
            raw_themes = report["top_themes"]
            themes = ", ".join(
                f"{item['theme']} ({item['count']}x)"
                for item in (raw_themes if isinstance(raw_themes, list) else [])[:4]
                if isinstance(item, dict)
            )
            return BotAction(
                chat_id=chat_id,
                text=(
                    f"{report['year']} in Review — a quiet account of grace:\n\n"
                    f"• {report['reflections']} reflections saved\n"
                    f"• {report['active_days']} days with prayer\n"
                    f"• Longest stretch: {report['longest_streak']} days\n"
                    f"• {report['graces']} graces recorded\n"
                    f"• {report['answered_intentions']} intentions marked answered\n"
                    f"• {report['novenas_completed']} novenas completed\n\n"
                    f"Recurring themes: {themes or 'quietly varied'}\n\n"
                    f"{report['closing']}"
                ),
            )

        if lower.startswith("/graces"):
            entries = self.service.journal.list_prayer_entries(limit=8)
            if not entries:
                return BotAction(
                    chat_id=chat_id,
                    text="No graces recorded yet. Reply /grace Title | what you noticed to begin.",
                )
            lines = ["Graces you have noticed:"]
            for entry in entries:
                mark = "★" if entry.is_answered else "•"
                lines.append(f"\n{mark} {entry.title} ({entry.date})\n{entry.text}")
            return BotAction(chat_id=chat_id, text="\n".join(lines))

        if lower.startswith("/grace"):
            body = raw_text[len("/grace") :].strip()
            if "|" not in body:
                return BotAction(
                    chat_id=chat_id,
                    text="Usage: /grace Title | what you noticed\nExample: /grace Healing | My father's test came back clear",
                )
            title, _, text = body.partition("|")
            if len(title.strip()) < 2 or len(text.strip()) < 2:
                return BotAction(chat_id=chat_id, text="Give both a title and a note.")
            entry = self.service.journal.add_prayer_entry(
                title=title.strip(),
                text=text.strip(),
                is_answered=True,
            )
            return BotAction(
                chat_id=chat_id,
                text=f"Recorded grace #{entry.id}: {entry.title}\nThank you for noticing it.",
            )

        if lower.startswith("/intend"):
            text = raw_text[len("/intend") :].strip()
            if len(text) < 2:
                return BotAction(
                    chat_id=chat_id,
                    text="Usage: /intend <who or what you are praying for>",
                )
            intention = self.service.journal.add_intention(text=text)
            return BotAction(
                chat_id=chat_id,
                text=(
                    f"Saved intention #{intention.id}: {intention.text}\n\n"
                    "I will keep it before the Lord with you."
                ),
            )

        if lower.startswith("/wipe"):
            deleted = self.service.clear_memory()
            return BotAction(
                chat_id=chat_id,
                text=f"Clean slate: cleared {deleted} saved reflection(s) from local season memory.",
            )

        # Default: Personal "Bring Your Day to Mass" check-in
        reply = self.service.personal_checkin(
            user_message=raw_text,
            offline=self.offline,
            demo=use_demo,
            remember=True,
        )
        return BotAction(chat_id=chat_id, text=reply.reflection)

    async def send_action(self, action: BotAction) -> None:
        """Deliver a BotAction (text chunks and optional MP3 audio) via Telegram Bot API."""
        if not self.bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN is not configured.")

        async with httpx.AsyncClient(timeout=30.0) as client:
            if action.audio_path and action.audio_path.exists():
                with action.audio_path.open("rb") as audio_file:
                    resp = await client.post(
                        f"{self.api_base}/sendAudio",
                        data={
                            "chat_id": str(action.chat_id),
                            "caption": action.text[:1000],
                            "title": action.audio_title,
                        },
                        files={"audio": (action.audio_path.name, audio_file, "audio/mpeg")},
                    )
                    resp.raise_for_status()
                return

            for chunk in split_telegram_text(action.text):
                resp = await client.post(
                    f"{self.api_base}/sendMessage",
                    json={"chat_id": action.chat_id, "text": chunk},
                )
                resp.raise_for_status()

    async def get_updates(self, *, offset: int | None = None, timeout: int = 25) -> list[dict[str, Any]]:
        """Poll Telegram getUpdates for local bot hosting."""
        if not self.bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN is not configured.")
        params: dict[str, Any] = {"timeout": timeout}
        if offset is not None:
            params["offset"] = offset
        async with httpx.AsyncClient(timeout=timeout + 10) as client:
            resp = await client.get(f"{self.api_base}/getUpdates", params=params)
            resp.raise_for_status()
            payload = resp.json()
            return list(payload.get("result") or [])
