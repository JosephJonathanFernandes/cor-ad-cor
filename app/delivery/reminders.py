"""Scheduled morning/evening Telegram prayer reminders."""

from __future__ import annotations

import asyncio
import datetime as dt
import logging

from app.config import Settings
from app.delivery.telegram_bot import BotAction, TelegramCompanionBot
from app.services.companion import CompanionService

logger = logging.getLogger(__name__)


def parse_hhmm(value: str) -> dt.time | None:
    """Parse 'HH:MM' into a time, returning None for empty or invalid values."""
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        hour_str, minute_str = raw.split(":", 1)
        hour, minute = int(hour_str), int(minute_str)
    except ValueError:
        logger.warning("Ignoring invalid reminder time %r (expected HH:MM).", value)
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        logger.warning("Ignoring out-of-range reminder time %r.", value)
        return None
    return dt.time(hour=hour, minute=minute)


def next_delay_seconds(now: dt.datetime, targets: list[dt.time]) -> float:
    """Return seconds until the next occurrence of any target time."""
    if not targets:
        return 0.0
    delays: list[float] = []
    for target in targets:
        candidate = now.replace(hour=target.hour, minute=target.minute, second=0, microsecond=0)
        if candidate <= now:
            candidate += dt.timedelta(days=1)
        delays.append((candidate - now).total_seconds())
    return min(delays)


def due_targets(
    now: dt.datetime,
    targets: list[dt.time],
    window_seconds: int = 90,
) -> list[dt.time]:
    """Return targets whose scheduled minute is within the window around `now`."""
    due: list[dt.time] = []
    for target in targets:
        scheduled = now.replace(hour=target.hour, minute=target.minute, second=0, microsecond=0)
        if abs((now - scheduled).total_seconds()) <= window_seconds:
            due.append(target)
    return due


def build_reminder_text(kind: str, service: CompanionService, *, offline: bool = False) -> str:
    """Compose a short, LLM-free reminder message for the Telegram chat."""
    day = service.get_day(offline=offline)
    open_intentions = service.journal.list_intentions(status="open", limit=3)
    intentions_block = (
        "\n\nIn your prayers:\n" + "\n".join(f"• {item.text}" for item in open_intentions)
        if open_intentions
        else ""
    )

    if kind == "evening":
        return (
            f"Good evening — {day.date} ({day.celebration_title}).\n\n"
            "Take 3 quiet minutes for tonight's Ignatian Examen. Reply here with:\n"
            "/examen gratitude | consolation | desolation\n"
            "or open the app for the guided version." + intentions_block
        )
    return (
        f"Good morning — {day.date} ({day.celebration_title}) · {day.season}.\n\n"
        "Today's Mass readings and reflection are ready.\n"
        "/today for the briefing · /rosary for today's mysteries" + intentions_block
    )


async def run_reminders(
    *,
    settings: Settings,
    service: CompanionService,
    sleep=asyncio.sleep,
    now_fn=dt.datetime.now,
) -> None:
    """Send configured reminders forever; the task is cancelled when the app shuts down."""
    morning = parse_hhmm(settings.reminder_morning_time)
    evening = parse_hhmm(settings.reminder_evening_time)
    targets: dict[str, dt.time] = {
        kind: value
        for kind, value in (("morning", morning), ("evening", evening))
        if value is not None
    }
    if not targets:
        return
    if not settings.telegram_bot_token.strip() or not settings.telegram_chat_id.strip():
        logger.warning(
            "Prayer reminders configured but TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID are missing."
        )
        return

    bot = TelegramCompanionBot(bot_token=settings.telegram_bot_token, service=service)
    chat_id = settings.telegram_chat_id.strip()
    logger.info(
        "Prayer reminders active: %s",
        ", ".join(f"{kind} {value.strftime('%H:%M')}" for kind, value in targets.items()),
    )

    times = list(targets.values())
    while True:
        await sleep(next_delay_seconds(now_fn(), times))
        now = now_fn()
        due = due_targets(now, times)
        for kind, target in targets.items():
            if target not in due:
                continue
            try:
                text = build_reminder_text(kind, service, offline=settings.reminder_offline)
                await bot.send_action(BotAction(chat_id=chat_id, text=text))
            except Exception as exc:
                logger.warning("%s reminder failed: %s", kind, exc)
