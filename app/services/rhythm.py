"""Gentle prayer-activity rhythm built from local journal, plan, and novena data."""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass

from app.memory.journal import JournalStore
from app.services.ccc_plan import PLAN_NAME


@dataclass(frozen=True)
class RhythmDay:
    """One day in the prayer-rhythm window."""

    date: str
    weekday: str
    active: bool
    sources: tuple[str, ...]


@dataclass(frozen=True)
class PrayerRhythm:
    """A pressure-free record of the days prayer happened."""

    days: tuple[RhythmDay, ...]
    active_days: int
    window_days: int

    def to_dict(self) -> dict[str, object]:
        return {
            "days": [asdict(day) for day in self.days],
            "active_days": self.active_days,
            "window_days": self.window_days,
        }


def _parse_day(value: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat((value or "")[:10])
    except ValueError:
        return None


def build_prayer_rhythm(
    journal: JournalStore,
    *,
    days: int = 14,
    today: dt.date | None = None,
) -> PrayerRhythm:
    """Collect prayer activity per day without turning it into a streak to protect."""
    end = today or dt.date.today()
    window = max(1, days)
    start = end - dt.timedelta(days=window - 1)
    sources: dict[str, set[str]] = {}

    def record(day: dt.date | None, source: str) -> None:
        if day is None or not (start <= day <= end):
            return
        sources.setdefault(day.isoformat(), set()).add(source)

    for entry in journal.list_entries(limit=500):
        record(_parse_day(entry.liturgical_date), "journal")
    for day_key in journal.list_plan_days(PLAN_NAME, since_day_key=start.isoformat()):
        record(_parse_day(day_key), "catechism")
    for novena in journal.list_novenas(limit=100):
        record(_parse_day(novena.last_prayed_on), "novena")
    for intention in journal.list_intentions(limit=500):
        record(_parse_day(intention.answered_at), "intention")
    for prayer_entry in journal.list_prayer_entries(limit=500):
        record(_parse_day(prayer_entry.date), "gratitude")
    with journal._connection() as conn:
        rule_days = conn.execute("SELECT DISTINCT date FROM prayer_rule_progress").fetchall()
    for row in rule_days:
        record(_parse_day(str(row["date"])), "rule")

    rhythm_days: list[RhythmDay] = []
    for offset in range(window):
        day = start + dt.timedelta(days=offset)
        key = day.isoformat()
        day_sources = tuple(sorted(sources.get(key, set())))
        rhythm_days.append(
            RhythmDay(
                date=key,
                weekday=day.strftime("%a"),
                active=bool(day_sources),
                sources=day_sources,
            )
        )

    return PrayerRhythm(
        days=tuple(rhythm_days),
        active_days=sum(1 for day in rhythm_days if day.active),
        window_days=window,
    )
