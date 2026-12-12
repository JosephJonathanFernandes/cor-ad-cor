"""Catholic days of obligation, fasting, and abstinence (United States norms)."""

from __future__ import annotations

import calendar
import datetime as dt
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class DayObligations:
    """Canonical obligations attached to one calendar day."""

    date: str
    is_holy_day: bool = False
    holy_day_title: str = ""
    is_fasting: bool = False
    is_abstinence: bool = False
    note: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def easter_sunday(year: int) -> dt.date:
    """Return Easter Sunday for a Gregorian year (anonymous computus)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month = (h + ell - 7 * m + 114) // 31
    day = ((h + ell - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def ash_wednesday(year: int) -> dt.date:
    """Return Ash Wednesday (46 days before Easter)."""
    return easter_sunday(year) - dt.timedelta(days=46)


def good_friday(year: int) -> dt.date:
    """Return Good Friday (2 days before Easter)."""
    return easter_sunday(year) - dt.timedelta(days=2)


_FIXED_HOLY_DAYS: dict[tuple[int, int], str] = {
    (1, 1): "Mary, Mother of God",
    (8, 15): "Assumption of the Blessed Virgin Mary",
    (11, 1): "All Saints",
    (12, 8): "Immaculate Conception",
    (12, 25): "Nativity of the Lord (Christmas)",
}

# Fixed solemnities dispense from Friday abstinence when they fall on a Friday.
_FIXED_SOLEMNITIES: set[tuple[int, int]] = {
    (1, 1),
    (1, 6),
    (3, 19),
    (3, 25),
    (6, 24),
    (6, 29),
    (8, 15),
    (11, 1),
    (12, 8),
    (12, 25),
}


def holy_days_of_obligation(year: int) -> dict[dt.date, str]:
    """Return non-Sunday holy days of obligation under United States norms.

    Epiphany, Ascension, and Corpus Christi are observed on Sundays in most US
    provinces. Saint Joseph and Saints Peter and Paul cease to be obligatory when
    they fall on a Saturday or Monday. Local dioceses may dispense or transfer.
    """
    days: dict[dt.date, str] = {
        dt.date(year, month, day): title
        for (month, day), title in _FIXED_HOLY_DAYS.items()
    }
    for month_day, title in (((3, 19), "Saint Joseph"), ((6, 29), "Saints Peter and Paul")):
        candidate = dt.date(year, *month_day)
        if candidate.weekday() not in (0, 5):
            days[candidate] = title
    return days


def obligations_for_date(day: dt.date) -> DayObligations:
    """Return holy-day, fasting, and abstinence flags for one date."""
    year = day.year
    easter = easter_sunday(year)
    ash = ash_wednesday(year)
    good = good_friday(year)
    holy_days = holy_days_of_obligation(year)

    is_holy = day in holy_days and day.weekday() != 6
    is_fasting = day in (ash, good)
    is_abstinence = is_fasting or (day.weekday() == 4 and ash < day < easter)
    if is_abstinence and not is_fasting and (day.month, day.day) in _FIXED_SOLEMNITIES:
        is_abstinence = False

    note = ""
    if is_fasting:
        note = "Fasting (ages 18-59: one full meal) and abstinence from meat (ages 14+)"
    elif is_abstinence:
        note = "Abstinence from meat (ages 14+)"
    elif is_holy:
        note = "Mass obligation; check your local diocese"

    return DayObligations(
        date=day.isoformat(),
        is_holy_day=is_holy,
        holy_day_title=holy_days.get(day, ""),
        is_fasting=is_fasting,
        is_abstinence=is_abstinence,
        note=note,
    )


def obligations_for_month(year: int, month: int) -> dict[str, DayObligations]:
    """Return only the days in a month that carry an obligation, keyed by ISO date."""
    _, num_days = calendar.monthrange(year, month)
    result: dict[str, DayObligations] = {}
    for day_num in range(1, num_days + 1):
        item = obligations_for_date(dt.date(year, month, day_num))
        if item.is_holy_day or item.is_fasting or item.is_abstinence:
            result[item.date] = item
    return result
