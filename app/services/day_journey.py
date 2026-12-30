"""A gentle hour-by-hour spiritual timeline and a grounded verse for the day."""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass

from app.data_sources.hours import get_prayer_for_hour
from app.data_sources.liturgy import LiturgicalDay
from app.rag.catechism import CatechismHit

_TIMELINE: tuple[tuple[int, str, str], ...] = (
    (6, "Morning", "Morning Offering and the Angelus — offer the day to the Lord."),
    (9, "Mid-Morning", "Sit with today's Mass readings and a Catechism paragraph."),
    (12, "Noon", "The Angelus or the Marian devotion of the season."),
    (15, "Afternoon", "A decade of the Rosary or a quiet Scripture passage."),
    (18, "Evening", "Give thanks, notice where grace showed up, and pray the Examen."),
    (21, "Night", "Night Prayer (Compline) and a peaceful rest."),
)


@dataclass(frozen=True)
class TimelineMoment:
    """One suggested moment of prayer in the day."""

    hour: int
    label: str
    time_label: str
    suggestion: str
    prayer_title: str
    is_now: bool = False
    is_next: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def build_day_timeline(
    *,
    day: LiturgicalDay,
    now: dt.datetime | None = None,
) -> dict[str, object]:
    """Return the day's prayer timeline with the current or next moment marked."""
    current = now or dt.datetime.now()
    moments: list[TimelineMoment] = []
    next_marked = False
    for hour, label, suggestion in _TIMELINE:
        prayer = get_prayer_for_hour(hour, season=day.season)
        is_now = hour <= current.hour < hour + 3
        is_next = False
        if not is_now and not next_marked and hour > current.hour:
            is_next = True
            next_marked = True
        moments.append(
            TimelineMoment(
                hour=hour,
                label=label,
                time_label=f"{hour:02d}:00",
                suggestion=suggestion,
                prayer_title=prayer.label,
                is_now=is_now,
                is_next=is_next,
            )
        )
    return {"date": day.date, "moments": [m.to_dict() for m in moments]}


def verse_of_the_day(day: LiturgicalDay, ccc_hits: list[CatechismHit]) -> dict[str, object]:
    """Choose one short grounded verse from today's Gospel, falling back to a CCC anchor."""
    gospel = next(
        (r for r in day.readings if "gospel" in r.label.lower()),
        None,
    )
    if gospel is not None:
        sentences = [
            part.strip()
            for part in gospel.text.replace("\n", " ").split(".")
            if 40 <= len(part.strip()) <= 260
        ]
        if sentences:
            return {
                "reference": f"{gospel.label} — {gospel.citation}".strip(" —"),
                "text": sentences[0].rstrip(",;:") + ".",
                "source": "gospel",
            }
    if ccc_hits:
        hit = ccc_hits[0]
        first_sentence = hit.text.replace("\n", " ").split(". ")[0].strip()
        if len(first_sentence) > 320:
            first_sentence = first_sentence[:317].rsplit(" ", 1)[0] + "…"
        return {
            "reference": hit.citation,
            "text": first_sentence,
            "source": "catechism",
        }
    return {
        "reference": day.celebration_title or day.date,
        "text": "The Lord is near to all who call upon him in truth.",
        "source": "psalm",
    }
