"""Catechism-in-a-Year reading plan built from the local CCC index."""

from __future__ import annotations

import calendar
import datetime as dt
from dataclasses import dataclass

from app.memory.journal import JournalStore
from app.rag.catechism import CatechismHit, CatechismIndex

PLAN_NAME = "ccc-in-a-year"
TOTAL_PARAGRAPHS = 2865


@dataclass(frozen=True)
class CccPlanDay:
    """One day of the Catechism reading plan with progress metadata."""

    date: str
    day_number: int
    total_days: int
    start_paragraph: int
    end_paragraph: int
    paragraphs: list[CatechismHit]
    completed: bool
    completed_days: int

    def to_dict(self) -> dict[str, object]:
        return {
            "date": self.date,
            "day_number": self.day_number,
            "total_days": self.total_days,
            "start_paragraph": self.start_paragraph,
            "end_paragraph": self.end_paragraph,
            "completed": self.completed,
            "completed_days": self.completed_days,
            "percent_complete": round(self.completed_days / self.total_days * 100, 1),
            "paragraphs": [
                {
                    "paragraph": hit.paragraph,
                    "citation": hit.citation,
                    "section": hit.section,
                    "text": hit.text,
                }
                for hit in self.paragraphs
            ],
        }


def plan_bounds(
    day_of_year: int,
    days_in_year: int,
    total: int = TOTAL_PARAGRAPHS,
) -> tuple[int, int]:
    """Split the CCC into a contiguous, gap-free range for one day of the year."""
    day = min(max(1, day_of_year), days_in_year)
    start = (day - 1) * total // days_in_year + 1
    end = day * total // days_in_year
    return start, min(max(end, start), total)


def build_ccc_plan_day(
    ccc_index: CatechismIndex,
    journal: JournalStore,
    target_date: dt.date,
) -> CccPlanDay:
    """Assemble one plan day: paragraph range, texts, completion, and yearly progress."""
    days_in_year = 366 if calendar.isleap(target_date.year) else 365
    day_number = target_date.timetuple().tm_yday
    start, end = plan_bounds(day_number, days_in_year)

    paragraphs: list[CatechismHit] = []
    for number in range(start, end + 1):
        hit = ccc_index.get_by_paragraph(number)
        if hit is not None:
            paragraphs.append(hit)

    day_key = target_date.isoformat()
    return CccPlanDay(
        date=day_key,
        day_number=day_number,
        total_days=days_in_year,
        start_paragraph=start,
        end_paragraph=end,
        paragraphs=paragraphs,
        completed=journal.is_plan_day_completed(PLAN_NAME, day_key),
        completed_days=journal.count_plan_days(PLAN_NAME, str(target_date.year)),
    )
