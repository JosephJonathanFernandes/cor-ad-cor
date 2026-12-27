"""Gentle devotional streaks and milestones from local prayer activity."""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass

from app.memory.journal import JournalStore
from app.services.rhythm import build_prayer_rhythm

MILESTONES: tuple[tuple[int, str], ...] = (
    (3, "Three days of showing up"),
    (7, "A week of prayer"),
    (30, "A month of quiet faithfulness"),
    (100, "One hundred days with the Lord"),
    (365, "A full year of prayer"),
)


@dataclass(frozen=True)
class StreakStatus:
    """A pressure-free streak summary with milestones reached."""

    current_streak: int
    longest_streak: int
    milestones: tuple[dict[str, object], ...]
    next_milestone: int | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _longest_run(active: list[bool]) -> int:
    best = 0
    run = 0
    for flag in active:
        run = run + 1 if flag else 0
        best = max(best, run)
    return best


def build_streak_status(
    journal: JournalStore,
    *,
    today: dt.date | None = None,
    window_days: int = 365,
) -> StreakStatus:
    """Compute current/longest streaks without guilt or pressure.

    An unprayed yesterday does not erase today's fresh start; the current streak
    counts back from today, or from yesterday if today has not been prayed yet.
    """
    end = today or dt.date.today()
    rhythm = build_prayer_rhythm(journal, days=window_days, today=end)
    flags = [day.active for day in rhythm.days]

    current = 0
    if flags:
        # If today is not yet prayed, count back from yesterday; today stays open.
        index = len(flags) - 1
        if not flags[index]:
            index -= 1
        while index >= 0 and flags[index]:
            current += 1
            index -= 1

    # Milestones should never disappear just because today has not been prayed yet.
    longest = max(
        _longest_run(flags),
        current + (1 if len(flags) > 1 and not flags[-1] and current > 0 else 0),
    )
    reached = [
        {"days": days, "title": title, "reached": longest >= days}
        for days, title in MILESTONES
    ]
    next_milestone = next((days for days, _ in MILESTONES if longest < days), None)

    return StreakStatus(
        current_streak=current,
        longest_streak=longest,
        milestones=tuple(reached),
        next_milestone=next_milestone,
    )
