"""Opt-in local SQLite journal for season-aware continuity and Confession prep."""

from __future__ import annotations

import collections
import datetime as dt
import json
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

EntryType = Literal["checkin", "examen"]

_THEME_PATTERNS: dict[str, re.Pattern[str]] = {
    "prayer dryness & distraction": re.compile(
        r"\b(dry|dryness|distract\w*|distant|numb|going through the motions|silence)\b", re.I
    ),
    "work burnout & exhaustion": re.compile(
        r"\b(burn\w*\s*out|exhaust\w*|tired|overwhelm\w*|overwork\w*|drained|deadline\w*)\b", re.I
    ),
    "impatience, anger & resentment": re.compile(
        r"\b(resent\w*|ang(er|ry)|impatient|irritat\w*|bitter\w*|snap\w*|frustrat\w*)\b", re.I
    ),
    "anxiety, fear & uncertainty": re.compile(
        r"\b(anxi(ous|ety)|afraid|fear\w*|worr(y|ied)|uncertain\w*|decision|panic)\b", re.I
    ),
    "guilt, habit & need for mercy": re.compile(
        r"\b(guilt\w*|shame|confess\w*|sin\w*|fail\w*|habit|tempt\w*|forgiv\w*)\b", re.I
    ),
    "family & relationship tension": re.compile(
        r"\b(family|spouse|marriage|child\w*|parent\w*|friend\w*|argued|conflict|lonely)\b", re.I
    ),
    "gratitude, peace & consolation": re.compile(
        r"\b(grateful|thank\w*|peace\w*|joy|grace|consol\w*|blessed|kindness)\b", re.I
    ),
    "trust & surrender": re.compile(
        r"\b(trust\w*|surrender\w*|will of god|letting go|patience|hope)\b", re.I
    ),
}


def _load_json_list(raw: str | None) -> list[str]:
    """Parse a JSON list column defensively so one corrupt row cannot break the journal."""
    try:
        value = json.loads(raw or "[]")
    except (TypeError, json.JSONDecodeError):
        return []
    return [str(item) for item in value] if isinstance(value, list) else []


def extract_themes(text: str) -> list[str]:
    """Identify spiritual and emotional themes present in a reflection note."""
    cleaned = text.strip()
    if not cleaned:
        return []
    matched = [label for label, pattern in _THEME_PATTERNS.items() if pattern.search(cleaned)]
    return matched or ["general daily reflection"]


@dataclass(frozen=True)
class JournalEntry:
    """Single opt-in reflection entry stored locally on the user's device."""

    id: int
    created_at: str
    liturgical_date: str
    season: str
    entry_type: EntryType
    user_note: str
    consolation: str = ""
    desolation: str = ""
    themes: list[str] = field(default_factory=list)
    ccc_citations: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class BookmarkEntry:
    """A saved companion reflection bookmarked by the user for later prayer."""

    id: int
    created_at: str
    liturgical_date: str
    category: str
    title: str
    content: str
    ccc_citations: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Novena:
    """A nine-day prayer commitment with daily progress."""

    id: int
    created_at: str
    title: str
    intention: str
    prayer: str
    started_on: str
    days_completed: int = 0
    last_prayed_on: str = ""
    status: str = "active"
    daily_intentions: list[str] = field(default_factory=list)

    @property
    def total_days(self) -> int:
        return 9


@dataclass(frozen=True)
class CustomPrayer:
    """A prayer written or pasted by the user and kept locally."""

    id: int
    created_at: str
    title: str
    text: str
    latin_text: str = ""


@dataclass(frozen=True)
class PrayerJournalEntry:
    """A private note of gratitude or an answer to prayer."""

    id: int
    created_at: str
    date: str
    title: str
    text: str
    category: str = "gratitude"
    is_answered: bool = False


@dataclass(frozen=True)
class PrayerIntention:
    """A local prayer intention with an open/answered state."""

    id: int
    created_at: str
    text: str
    status: str = "open"
    note: str = ""
    answered_at: str = ""


@dataclass(frozen=True)
class SeasonMemorySummary:
    """Aggregated spiritual continuity patterns across a liturgical season."""

    total_entries: int
    season: str
    top_themes: list[tuple[str, int]]
    recent_entries: list[JournalEntry]
    distinct_days: int = 0
    last_entry_date: str = ""

    def prompt_context(self) -> str:
        """Render a concise, privacy-respecting summary for the companion LLM prompt."""
        if self.total_entries == 0:
            return "No prior saved reflections in local season memory."

        themes_str = ", ".join(f"{theme} ({count}x)" for theme, count in self.top_themes[:4])
        lines = [
            f"Saved entries in current memory ({self.season or 'All Seasons'}): {self.total_entries}",
            f"Recurring themes noticed across days: {themes_str or 'None yet'}",
            "Recent brief notes from the user:",
        ]
        for entry in self.recent_entries[:4]:
            if entry.entry_type == "examen":
                detail = (
                    f"Examen — Consolation: '{entry.consolation[:90]}' | "
                    f"Desolation/Resistance: '{entry.desolation[:90]}'"
                )
            else:
                detail = f"Check-In — '{entry.user_note[:120]}'"
            lines.append(f"- [{entry.liturgical_date} / {entry.season}] {detail}")
        return "\n".join(lines)


class JournalStore:
    """Local SQLite store for opt-in personal check-ins and evening Examens."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Open a SQLite connection and always close it, even when a query raises."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS journal_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    liturgical_date TEXT NOT NULL,
                    season TEXT NOT NULL,
                    entry_type TEXT NOT NULL,
                    user_note TEXT NOT NULL,
                    consolation TEXT NOT NULL DEFAULT '',
                    desolation TEXT NOT NULL DEFAULT '',
                    themes_json TEXT NOT NULL DEFAULT '[]',
                    ccc_citations_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bookmarks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    liturgical_date TEXT NOT NULL,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    ccc_citations_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prayer_intentions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    text TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open',
                    note TEXT NOT NULL DEFAULT '',
                    answered_at TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS custom_prayers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    title TEXT NOT NULL,
                    text TEXT NOT NULL,
                    latin_text TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prayer_journal (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    date TEXT NOT NULL,
                    title TEXT NOT NULL,
                    text TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'gratitude',
                    is_answered INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prayer_rule_settings (
                    position INTEGER PRIMARY KEY,
                    practice TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prayer_rule_progress (
                    date TEXT NOT NULL,
                    practice TEXT NOT NULL,
                    PRIMARY KEY (date, practice)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reading_plan_progress (
                    plan TEXT NOT NULL,
                    day_key TEXT NOT NULL,
                    completed_at TEXT NOT NULL,
                    PRIMARY KEY (plan, day_key)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS novenas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    title TEXT NOT NULL,
                    intention TEXT NOT NULL DEFAULT '',
                    prayer TEXT NOT NULL DEFAULT '',
                    started_on TEXT NOT NULL,
                    days_completed INTEGER NOT NULL DEFAULT 0,
                    last_prayed_on TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'active',
                    daily_intentions_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            conn.commit()

    def add_entry(
        self,
        *,
        liturgical_date: str,
        season: str,
        entry_type: EntryType,
        user_note: str,
        consolation: str = "",
        desolation: str = "",
        ccc_citations: list[str] | None = None,
    ) -> JournalEntry:
        """Persist an opt-in check-in or Examen entry and tag its themes."""
        combined_text = " ".join(part for part in (user_note, consolation, desolation) if part)
        themes = extract_themes(combined_text)
        citations = ccc_citations or []
        now_iso = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")

        with self._connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO journal_entries (
                    created_at, liturgical_date, season, entry_type,
                    user_note, consolation, desolation, themes_json, ccc_citations_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now_iso,
                    liturgical_date,
                    season,
                    entry_type,
                    user_note.strip(),
                    consolation.strip(),
                    desolation.strip(),
                    json.dumps(themes),
                    json.dumps(citations),
                ),
            )
            conn.commit()
            entry_id = int(cursor.lastrowid or 0)

        return JournalEntry(
            id=entry_id,
            created_at=now_iso,
            liturgical_date=liturgical_date,
            season=season,
            entry_type=entry_type,
            user_note=user_note.strip(),
            consolation=consolation.strip(),
            desolation=desolation.strip(),
            themes=themes,
            ccc_citations=citations,
        )

    def list_entries(
        self,
        *,
        limit: int = 20,
        season: str | None = None,
        query: str | None = None,
    ) -> list[JournalEntry]:
        """Return recent saved entries, optionally filtered by season or free-text search."""
        sql = "SELECT * FROM journal_entries"
        conditions: list[str] = []
        params: list[object] = []
        if season:
            conditions.append("LOWER(season) = LOWER(?)")
            params.append(season)
        if query and query.strip():
            like = f"%{query.strip()}%"
            conditions.append(
                "(user_note LIKE ? OR consolation LIKE ? OR desolation LIKE ? OR themes_json LIKE ?)"
            )
            params.extend([like, like, like, like])
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        with self._connection() as conn:
            rows = conn.execute(sql, params).fetchall()

        return [self._row_to_entry(row) for row in rows]

    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> JournalEntry:
        return JournalEntry(
            id=int(row["id"]),
            created_at=str(row["created_at"]),
            liturgical_date=str(row["liturgical_date"]),
            season=str(row["season"]),
            entry_type=row["entry_type"],
            user_note=str(row["user_note"]),
            consolation=str(row["consolation"]),
            desolation=str(row["desolation"]),
            themes=_load_json_list(row["themes_json"]),
            ccc_citations=_load_json_list(row["ccc_citations_json"]),
        )

    def get_entry(self, entry_id: int) -> JournalEntry | None:
        """Return one saved reflection by ID."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM journal_entries WHERE id = ?",
                (entry_id,),
            ).fetchone()
        return self._row_to_entry(row) if row is not None else None

    def update_entry(
        self,
        entry_id: int,
        *,
        user_note: str | None = None,
        consolation: str | None = None,
        desolation: str | None = None,
    ) -> JournalEntry | None:
        """Update editable fields of a saved entry and re-tag its themes."""
        current = self.get_entry(entry_id)
        if current is None:
            return None

        note = current.user_note if user_note is None else user_note.strip()
        cons = current.consolation if consolation is None else consolation.strip()
        des = current.desolation if desolation is None else desolation.strip()
        themes = extract_themes(" ".join(part for part in (note, cons, des) if part))

        with self._connection() as conn:
            conn.execute(
                """
                UPDATE journal_entries
                SET user_note = ?, consolation = ?, desolation = ?, themes_json = ?
                WHERE id = ?
                """,
                (note, cons, des, json.dumps(themes), entry_id),
            )
            conn.commit()
        return self.get_entry(entry_id)

    def season_summary(
        self,
        *,
        season: str | None = None,
        limit: int = 20,
        query: str | None = None,
    ) -> SeasonMemorySummary:
        """Summarize recurring themes and recent entries for continuity & Confession prep."""
        entries = self.list_entries(limit=limit, season=season, query=query)
        if not entries and season and not query:
            # Fall back to all entries if none match the specific season string yet
            entries = self.list_entries(limit=limit, season=None)

        counter: collections.Counter[str] = collections.Counter()
        for entry in entries:
            counter.update(entry.themes)

        distinct_days = len({entry.liturgical_date for entry in entries if entry.liturgical_date})
        last_entry_date = entries[0].liturgical_date if entries else ""

        return SeasonMemorySummary(
            total_entries=len(entries),
            season=season or (entries[0].season if entries else "Ordinary Time"),
            top_themes=counter.most_common(6),
            recent_entries=entries[:6],
            distinct_days=distinct_days,
            last_entry_date=last_entry_date,
        )

    def clear_all(self) -> int:
        """Delete all stored journal entries (e.g., after Confession or on user request)."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM journal_entries")
            conn.commit()
            return int(cursor.rowcount or 0)

    def delete_entry(self, entry_id: int) -> bool:
        """Delete a single saved reflection by ID; returns False when it does not exist."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM journal_entries WHERE id = ?", (entry_id,))
            conn.commit()
            return int(cursor.rowcount or 0) > 0

    def add_bookmark(
        self,
        *,
        liturgical_date: str,
        category: str,
        title: str,
        content: str,
        ccc_citations: list[str] | None = None,
    ) -> BookmarkEntry:
        """Save a meaningful reflection to the user's local spiritual treasury."""
        now_iso = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        citations = ccc_citations or []
        with self._connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO bookmarks (
                    created_at, liturgical_date, category, title, content, ccc_citations_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    now_iso,
                    liturgical_date.strip(),
                    category.strip(),
                    title.strip(),
                    content.strip(),
                    json.dumps(citations),
                ),
            )
            conn.commit()
            bookmark_id = int(cursor.lastrowid or 0)
        return BookmarkEntry(
            id=bookmark_id,
            created_at=now_iso,
            liturgical_date=liturgical_date.strip(),
            category=category.strip(),
            title=title.strip(),
            content=content.strip(),
            ccc_citations=citations,
        )

    def list_bookmarks(self, *, limit: int = 50, query: str | None = None) -> list[BookmarkEntry]:
        """Return saved reflections ordered newest first, optionally filtered by search text."""
        sql = "SELECT * FROM bookmarks"
        params: list[object] = []
        if query and query.strip():
            like = f"%{query.strip()}%"
            sql += " WHERE title LIKE ? OR content LIKE ? OR category LIKE ?"
            params.extend([like, like, like])
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [
            BookmarkEntry(
                id=int(row["id"]),
                created_at=str(row["created_at"]),
                liturgical_date=str(row["liturgical_date"]),
                category=str(row["category"]),
                title=str(row["title"]),
                content=str(row["content"]),
                ccc_citations=_load_json_list(row["ccc_citations_json"]),
            )
            for row in rows
        ]

    def delete_bookmark(self, bookmark_id: int) -> bool:
        """Remove a single saved bookmark by ID."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM bookmarks WHERE id = ?", (bookmark_id,))
            conn.commit()
            return int(cursor.rowcount or 0) > 0

    @staticmethod
    def _row_to_intention(row: sqlite3.Row) -> PrayerIntention:
        return PrayerIntention(
            id=int(row["id"]),
            created_at=str(row["created_at"]),
            text=str(row["text"]),
            status=str(row["status"]),
            note=str(row["note"]),
            answered_at=str(row["answered_at"]),
        )

    @staticmethod
    def _row_to_prayer_entry(row: sqlite3.Row) -> PrayerJournalEntry:
        return PrayerJournalEntry(
            id=int(row["id"]),
            created_at=str(row["created_at"]),
            date=str(row["date"]),
            title=str(row["title"]),
            text=str(row["text"]),
            category=str(row["category"]),
            is_answered=bool(row["is_answered"]),
        )

    def add_prayer_entry(
        self,
        *,
        title: str,
        text: str,
        category: str = "gratitude",
        date: str | None = None,
        is_answered: bool = False,
    ) -> PrayerJournalEntry:
        """Record a gratitude note or an answer to prayer locally."""
        cleaned_title = title.strip()
        cleaned_text = text.strip()
        if not cleaned_title or not cleaned_text:
            raise ValueError("A prayer journal entry needs a title and text.")
        now_iso = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        entry_date = date or dt.date.today().isoformat()
        cleaned_category = category.strip().lower()[:32] or "gratitude"
        with self._connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO prayer_journal (created_at, date, title, text, category, is_answered)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    now_iso,
                    entry_date,
                    cleaned_title,
                    cleaned_text,
                    cleaned_category,
                    int(is_answered),
                ),
            )
            conn.commit()
            entry_id = int(cursor.lastrowid or 0)
        return PrayerJournalEntry(
            id=entry_id,
            created_at=now_iso,
            date=entry_date,
            title=cleaned_title,
            text=cleaned_text,
            category=cleaned_category,
            is_answered=is_answered,
        )

    def list_prayer_entries(
        self, *, category: str | None = None, limit: int = 100
    ) -> list[PrayerJournalEntry]:
        """Return saved prayer journal entries, newest first."""
        sql = "SELECT * FROM prayer_journal"
        params: list[object] = []
        if category:
            sql += " WHERE category = ?"
            params.append(category.strip().lower())
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_prayer_entry(row) for row in rows]

    def delete_prayer_entry(self, entry_id: int) -> bool:
        """Remove a prayer journal entry by ID."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM prayer_journal WHERE id = ?", (entry_id,))
            conn.commit()
            return int(cursor.rowcount or 0) > 0

    def add_intention(self, *, text: str, note: str = "") -> PrayerIntention:
        """Save a prayer intention locally and return the stored record."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Prayer intention text cannot be empty.")
        now_iso = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        with self._connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO prayer_intentions (created_at, text, status, note, answered_at)
                VALUES (?, ?, 'open', ?, '')
                """,
                (now_iso, cleaned, note.strip()),
            )
            conn.commit()
            intention_id = int(cursor.lastrowid or 0)
        return PrayerIntention(
            id=intention_id,
            created_at=now_iso,
            text=cleaned,
            note=note.strip(),
        )

    def list_intentions(
        self,
        *,
        status: str | None = None,
        limit: int = 100,
    ) -> list[PrayerIntention]:
        """Return prayer intentions, open ones first, optionally filtered by status."""
        query = "SELECT * FROM prayer_intentions"
        params: list[object] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY CASE WHEN status = 'answered' THEN 1 ELSE 0 END, id DESC LIMIT ?"
        params.append(limit)
        with self._connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_intention(row) for row in rows]

    def get_intention(self, intention_id: int) -> PrayerIntention | None:
        """Return one intention by ID."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM prayer_intentions WHERE id = ?",
                (intention_id,),
            ).fetchone()
        return self._row_to_intention(row) if row is not None else None

    def update_intention(
        self,
        intention_id: int,
        *,
        status: str | None = None,
        note: str | None = None,
    ) -> PrayerIntention | None:
        """Update an intention's status/note; marks (or clears) the answered timestamp."""
        current = self.get_intention(intention_id)
        if current is None:
            return None

        new_status = status if status in ("open", "answered") else current.status
        new_note = current.note if note is None else note.strip()
        answered_at = current.answered_at
        if new_status == "answered" and current.status != "answered":
            answered_at = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        elif new_status == "open":
            answered_at = ""

        with self._connection() as conn:
            conn.execute(
                "UPDATE prayer_intentions SET status = ?, note = ?, answered_at = ? WHERE id = ?",
                (new_status, new_note, answered_at, intention_id),
            )
            conn.commit()
        return self.get_intention(intention_id)

    def delete_intention(self, intention_id: int) -> bool:
        """Remove a prayer intention by ID."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM prayer_intentions WHERE id = ?", (intention_id,))
            conn.commit()
            return int(cursor.rowcount or 0) > 0

    def add_custom_prayer(
        self,
        *,
        title: str,
        text: str,
        latin_text: str = "",
    ) -> CustomPrayer:
        """Save a user-authored prayer locally."""
        cleaned_title = title.strip()
        cleaned_text = text.strip()
        if not cleaned_title or not cleaned_text:
            raise ValueError("A custom prayer needs both a title and text.")
        now_iso = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        with self._connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO custom_prayers (created_at, title, text, latin_text)
                VALUES (?, ?, ?, ?)
                """,
                (now_iso, cleaned_title, cleaned_text, latin_text.strip()),
            )
            conn.commit()
            prayer_id = int(cursor.lastrowid or 0)
        return CustomPrayer(
            id=prayer_id,
            created_at=now_iso,
            title=cleaned_title,
            text=cleaned_text,
            latin_text=latin_text.strip(),
        )

    def list_custom_prayers(self, *, limit: int = 100) -> list[CustomPrayer]:
        """Return user-authored prayers, newest first."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM custom_prayers ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            CustomPrayer(
                id=int(row["id"]),
                created_at=str(row["created_at"]),
                title=str(row["title"]),
                text=str(row["text"]),
                latin_text=str(row["latin_text"]),
            )
            for row in rows
        ]

    def delete_custom_prayer(self, prayer_id: int) -> bool:
        """Remove a user-authored prayer by ID."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM custom_prayers WHERE id = ?", (prayer_id,))
            conn.commit()
            return int(cursor.rowcount or 0) > 0

    def set_prayer_rule_practices(self, practices: list[str]) -> None:
        """Persist the user's chosen daily prayer rule practices."""
        with self._connection() as conn:
            conn.execute("DELETE FROM prayer_rule_settings")
            conn.executemany(
                "INSERT INTO prayer_rule_settings (position, practice) VALUES (?, ?)",
                list(enumerate(practices, start=1)),
            )
            conn.commit()

    def get_prayer_rule_practices(self) -> list[str]:
        """Return the saved prayer rule, or an empty list when using defaults."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT practice FROM prayer_rule_settings ORDER BY position"
            ).fetchall()
        return [str(row["practice"]) for row in rows]

    def set_prayer_rule_practice(
        self,
        date_key: str,
        practice: str,
        completed: bool,
    ) -> None:
        """Record whether one practice in the daily prayer rule was prayed."""
        with self._connection() as conn:
            if completed:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO prayer_rule_progress (date, practice)
                    VALUES (?, ?)
                    """,
                    (date_key, practice.strip()),
                )
            else:
                conn.execute(
                    "DELETE FROM prayer_rule_progress WHERE date = ? AND practice = ?",
                    (date_key, practice.strip()),
                )
            conn.commit()

    def list_prayer_rule_practices(self, date_key: str) -> list[str]:
        """Return the practices completed on a given date."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT practice FROM prayer_rule_progress WHERE date = ? ORDER BY practice",
                (date_key,),
            ).fetchall()
        return [str(row["practice"]) for row in rows]

    def set_plan_day(self, plan: str, day_key: str, completed: bool) -> None:
        """Record or clear completion of one day in a named reading plan."""
        with self._connection() as conn:
            if completed:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO reading_plan_progress (plan, day_key, completed_at)
                    VALUES (?, ?, ?)
                    """,
                    (plan, day_key, dt.datetime.now(dt.UTC).isoformat(timespec="seconds")),
                )
            else:
                conn.execute(
                    "DELETE FROM reading_plan_progress WHERE plan = ? AND day_key = ?",
                    (plan, day_key),
                )
            conn.commit()

    def is_plan_day_completed(self, plan: str, day_key: str) -> bool:
        """Return True when a plan day has already been completed."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM reading_plan_progress WHERE plan = ? AND day_key = ?",
                (plan, day_key),
            ).fetchone()
        return row is not None

    def list_plan_days(self, plan: str, since_day_key: str = "") -> list[str]:
        """Return completed plan day keys on or after `since_day_key`."""
        with self._connection() as conn:
            if since_day_key:
                rows = conn.execute(
                    """
                    SELECT day_key FROM reading_plan_progress
                    WHERE plan = ? AND day_key >= ?
                    ORDER BY day_key
                    """,
                    (plan, since_day_key),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT day_key FROM reading_plan_progress WHERE plan = ? ORDER BY day_key",
                    (plan,),
                ).fetchall()
        return [str(row["day_key"]) for row in rows]

    def count_plan_days(self, plan: str, year_prefix: str = "") -> int:
        """Count completed plan days, optionally restricted to a year ('2026')."""
        with self._connection() as conn:
            if year_prefix:
                row = conn.execute(
                    """
                    SELECT COUNT(*) AS n FROM reading_plan_progress
                    WHERE plan = ? AND day_key LIKE ?
                    """,
                    (plan, f"{year_prefix}-%"),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT COUNT(*) AS n FROM reading_plan_progress WHERE plan = ?",
                    (plan,),
                ).fetchone()
        return int(row["n"]) if row is not None else 0

    @staticmethod
    def _row_to_novena(row: sqlite3.Row) -> Novena:
        return Novena(
            id=int(row["id"]),
            created_at=str(row["created_at"]),
            title=str(row["title"]),
            intention=str(row["intention"]),
            prayer=str(row["prayer"]),
            started_on=str(row["started_on"]),
            days_completed=int(row["days_completed"]),
            last_prayed_on=str(row["last_prayed_on"]),
            status=str(row["status"]),
            daily_intentions=_load_json_list(row["daily_intentions_json"]),
        )

    def add_novena(
        self,
        *,
        title: str,
        intention: str = "",
        prayer: str = "",
        daily_intentions: list[str] | None = None,
        started_on: str | None = None,
        days_completed: int = 0,
        last_prayed_on: str = "",
        status: str = "active",
    ) -> Novena:
        """Start (or restore) a nine-day novena and return the stored record."""
        cleaned = title.strip()
        if not cleaned:
            raise ValueError("Novena title cannot be empty.")
        now_iso = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        start = started_on or dt.date.today().isoformat()
        intentions = [str(i).strip() for i in (daily_intentions or []) if str(i).strip()][:9]
        completed = max(0, min(int(days_completed), 9))
        resolved_status = "completed" if completed >= 9 else ("active" if status != "active" else status)
        with self._connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO novenas (
                    created_at, title, intention, prayer, started_on,
                    days_completed, last_prayed_on, status, daily_intentions_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now_iso,
                    cleaned,
                    intention.strip(),
                    prayer.strip(),
                    start,
                    completed,
                    last_prayed_on.strip(),
                    resolved_status,
                    json.dumps(intentions),
                ),
            )
            conn.commit()
            novena_id = int(cursor.lastrowid or 0)
        return Novena(
            id=novena_id,
            created_at=now_iso,
            title=cleaned,
            intention=intention.strip(),
            prayer=prayer.strip(),
            started_on=start,
            days_completed=completed,
            last_prayed_on=last_prayed_on.strip(),
            status=resolved_status,
            daily_intentions=intentions,
        )

    def list_novenas(self, *, status: str | None = None, limit: int = 50) -> list[Novena]:
        """Return novenas, active ones first."""
        query = "SELECT * FROM novenas"
        params: list[object] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY CASE WHEN status = 'completed' THEN 1 ELSE 0 END, id DESC LIMIT ?"
        params.append(limit)
        with self._connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_novena(row) for row in rows]

    def get_novena(self, novena_id: int) -> Novena | None:
        """Return one novena by ID."""
        with self._connection() as conn:
            row = conn.execute("SELECT * FROM novenas WHERE id = ?", (novena_id,)).fetchone()
        return self._row_to_novena(row) if row is not None else None

    def pray_novena(self, novena_id: int) -> Novena | None:
        """Mark today's day of a novena as prayed (at most once per calendar day)."""
        current = self.get_novena(novena_id)
        if current is None:
            return None
        today = dt.date.today().isoformat()
        if current.status != "active" or current.last_prayed_on == today:
            return current

        days = min(current.days_completed + 1, current.total_days)
        status = "completed" if days >= current.total_days else "active"
        with self._connection() as conn:
            conn.execute(
                "UPDATE novenas SET days_completed = ?, last_prayed_on = ?, status = ? WHERE id = ?",
                (days, today, status, novena_id),
            )
            conn.commit()
        return self.get_novena(novena_id)

    def delete_novena(self, novena_id: int) -> bool:
        """Remove a novena by ID."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM novenas WHERE id = ?", (novena_id,))
            conn.commit()
            return int(cursor.rowcount or 0) > 0
