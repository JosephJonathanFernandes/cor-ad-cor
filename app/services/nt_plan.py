"""New Testament in a Year reading plan."""

from __future__ import annotations

import calendar
import datetime as dt
from dataclasses import dataclass

from app.memory.journal import JournalStore

PLAN_NAME = "nt-in-a-year"

# Chapter counts for the 27 New Testament books (260 chapters total).
NT_BOOKS: tuple[tuple[str, int], ...] = (
    ("Matthew", 28),
    ("Mark", 16),
    ("Luke", 24),
    ("John", 21),
    ("Acts", 28),
    ("Romans", 16),
    ("1 Corinthians", 16),
    ("2 Corinthians", 13),
    ("Galatians", 6),
    ("Ephesians", 6),
    ("Philippians", 4),
    ("Colossians", 4),
    ("1 Thessalonians", 5),
    ("2 Thessalonians", 3),
    ("1 Timothy", 6),
    ("2 Timothy", 4),
    ("Titus", 3),
    ("Philemon", 1),
    ("Hebrews", 13),
    ("James", 5),
    ("1 Peter", 5),
    ("2 Peter", 3),
    ("1 John", 5),
    ("2 John", 1),
    ("3 John", 1),
    ("Jude", 1),
    ("Revelation", 22),
)


def nt_chapter_sequence() -> list[str]:
    """Return every New Testament chapter reference in canonical order."""
    return [
        f"{book} {chapter}"
        for book, chapters in NT_BOOKS
        for chapter in range(1, chapters + 1)
    ]


def nt_plan_bounds(day_of_year: int, days_in_year: int, total: int = 260) -> tuple[int, int]:
    """Return the 0-based half-open chapter range for one day (may be empty)."""
    day = min(max(1, day_of_year), days_in_year)
    start = (day - 1) * total // days_in_year
    end = day * total // days_in_year
    return start, end


@dataclass(frozen=True)
class NtPlanDay:
    """One day of the New Testament reading plan."""

    date: str
    day_number: int
    total_days: int
    chapters: tuple[str, ...]
    completed: bool
    completed_days: int
    total_chapters: int

    def to_dict(self) -> dict[str, object]:
        return {
            "date": self.date,
            "day_number": self.day_number,
            "total_days": self.total_days,
            "chapters": list(self.chapters),
            "completed": self.completed,
            "completed_days": self.completed_days,
            "total_chapters": self.total_chapters,
            "percent_complete": round(self.completed_days / self.total_days * 100, 1),
        }


def build_nt_plan_day(journal: JournalStore, target_date: dt.date) -> NtPlanDay:
    """Assemble one New Testament plan day with progress."""
    days_in_year = 366 if calendar.isleap(target_date.year) else 365
    day_number = target_date.timetuple().tm_yday
    sequence = nt_chapter_sequence()
    start, end = nt_plan_bounds(day_number, days_in_year, total=len(sequence))
    day_key = target_date.isoformat()
    return NtPlanDay(
        date=day_key,
        day_number=day_number,
        total_days=days_in_year,
        chapters=tuple(sequence[start:end]),
        completed=journal.is_plan_day_completed(PLAN_NAME, day_key),
        completed_days=journal.count_plan_days(PLAN_NAME, str(target_date.year)),
        total_chapters=len(sequence),
    )
