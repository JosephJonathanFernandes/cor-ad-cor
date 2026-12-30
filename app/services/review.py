"""A contemplative annual review built entirely from local, opt-in data."""

from __future__ import annotations

import collections
import datetime as dt

from app.memory.journal import JournalStore
from app.services.streaks import build_streak_status


def build_annual_review(journal: JournalStore, year: int) -> dict[str, object]:
    """Summarize a year of prayer without scoring or judgment."""
    entries = journal.list_entries(limit=1000)
    bookmarks = journal.list_bookmarks(limit=1000)
    intentions = journal.list_intentions(limit=1000)
    novenas = journal.list_novenas(limit=1000)
    graces = journal.list_prayer_entries(limit=1000)

    prefix = f"{year}-"
    year_entries = [e for e in entries if e.liturgical_date.startswith(prefix)]
    year_graces = [e for e in graces if e.date.startswith(prefix)]
    answered = [i for i in intentions if i.status == "answered" and i.answered_at.startswith(prefix)]
    themes: collections.Counter[str] = collections.Counter()
    for entry in year_entries:
        themes.update(entry.themes)

    active_days = len(
        {
            day
            for day in [
                *[e.liturgical_date for e in year_entries],
                *[e.date for e in year_graces],
                *[i.answered_at[:10] for i in answered],
                *[
                    key
                    for key in journal.list_plan_days("ccc-in-a-year", since_day_key=f"{year}-01-01")
                    if key.startswith(prefix)
                ],
                *[
                    key
                    for key in journal.list_plan_days("nt-in-a-year", since_day_key=f"{year}-01-01")
                    if key.startswith(prefix)
                ],
            ]
            if day.startswith(prefix)
        }
    )

    streak = build_streak_status(journal, today=dt.date(year, 12, 31))
    return {
        "year": year,
        "reflections": len(year_entries),
        "bookmarks": len(bookmarks),
        "intentions": len(intentions),
        "answered_intentions": len(answered),
        "graces": len(year_graces),
        "novenas_completed": sum(1 for n in novenas if n.status == "completed"),
        "active_days": active_days,
        "longest_streak": streak.longest_streak,
        "milestones_reached": [m["days"] for m in streak.milestones if m["reached"]],
        "top_themes": [{"theme": name, "count": count} for name, count in themes.most_common(6)],
        "closing": (
            "Every quiet day of prayer has been received. "
            "Give thanks for what God has done, and begin the next year unhurried."
        ),
    }
