"""A user-owned daily prayer rule checklist that feeds the gentle rhythm view."""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass

from app.memory.journal import JournalStore

DEFAULT_PRACTICES: tuple[str, ...] = (
    "Morning offering",
    "Today's Mass readings",
    "A Scripture or Catechism passage",
    "Rosary or a devotion",
    "Evening Examen",
)


@dataclass(frozen=True)
class PrayerRuleStatus:
    """Today's checklist state for the user's prayer rule."""

    date: str
    practices: tuple[str, ...]
    completed: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            **asdict(self),
            "total": len(self.practices),
            "done": len(self.completed),
        }


def load_prayer_rule(
    journal: JournalStore,
    *,
    target_date: dt.date | None = None,
    practices: list[str] | None = None,
) -> PrayerRuleStatus:
    """Return today's practices, stored custom list (if any), and completion flags."""
    day = target_date or dt.date.today()
    key = day.isoformat()
    stored = [str(item).strip() for item in (practices or journal.get_prayer_rule_practices()) if str(item).strip()][:8]
    chosen = tuple(stored) if stored else DEFAULT_PRACTICES
    completed = tuple(
        practice for practice in journal.list_prayer_rule_practices(key) if practice in chosen
    )
    return PrayerRuleStatus(date=key, practices=chosen, completed=completed)
