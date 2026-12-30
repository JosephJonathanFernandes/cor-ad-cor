"""Unified, local-only search across personal reflections and saved content."""

from __future__ import annotations

from dataclasses import dataclass

from app.memory.journal import JournalStore


@dataclass(frozen=True)
class SearchResult:
    """One matching item from the user's local data."""

    kind: str
    id: int
    title: str
    excerpt: str
    date: str

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "id": self.id,
            "title": self.title,
            "excerpt": self.excerpt,
            "date": self.date,
        }


def _excerpt(text: str, needle: str, radius: int = 70) -> str:
    cleaned = " ".join(text.split())
    index = cleaned.lower().find(needle)
    if index < 0:
        return cleaned[: radius * 2]
    start = max(0, index - radius)
    end = min(len(cleaned), index + len(needle) + radius)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(cleaned) else ""
    return f"{prefix}{cleaned[start:end]}{suffix}"


def search_personal_data(
    journal: JournalStore,
    query: str,
    *,
    limit: int = 40,
) -> list[SearchResult]:
    """Search all local saved items; returns nothing for empty or short queries."""
    needle = query.strip().lower()
    if len(needle) < 2:
        return []

    results: list[SearchResult] = []

    def matches(*fields: str) -> bool:
        return any(needle in field.lower() for field in fields)

    for entry in journal.list_entries(limit=1000):
        if matches(entry.user_note, entry.consolation, entry.desolation, " ".join(entry.themes)):
            text = entry.user_note or entry.consolation or entry.desolation
            results.append(
                SearchResult(
                    kind="reflection",
                    id=entry.id,
                    title=f"{entry.entry_type.title()} — {entry.liturgical_date}",
                    excerpt=_excerpt(text, needle),
                    date=entry.liturgical_date,
                )
            )

    for bookmark in journal.list_bookmarks(limit=1000):
        if matches(bookmark.title, bookmark.content, bookmark.category):
            results.append(
                SearchResult(
                    kind="bookmark",
                    id=bookmark.id,
                    title=bookmark.title,
                    excerpt=_excerpt(bookmark.content, needle),
                    date=bookmark.liturgical_date,
                )
            )

    for intention in journal.list_intentions(limit=1000):
        if matches(intention.text, intention.note):
            results.append(
                SearchResult(
                    kind="intention",
                    id=intention.id,
                    title=intention.text,
                    excerpt=_excerpt(intention.note, needle) if intention.note else "Prayer intention",
                    date=intention.created_at[:10],
                )
            )

    for novena in journal.list_novenas(limit=1000):
        if matches(novena.title, novena.intention, novena.prayer, " ".join(novena.daily_intentions)):
            results.append(
                SearchResult(
                    kind="novena",
                    id=novena.id,
                    title=novena.title,
                    excerpt=_excerpt(novena.intention or novena.prayer, needle),
                    date=novena.started_on,
                )
            )

    for grace in journal.list_prayer_entries(limit=1000):
        if matches(grace.title, grace.text, grace.category):
            results.append(
                SearchResult(
                    kind="grace",
                    id=grace.id,
                    title=grace.title,
                    excerpt=_excerpt(grace.text, needle),
                    date=grace.date,
                )
            )

    for prayer in journal.list_custom_prayers(limit=1000):
        if matches(prayer.title, prayer.text, prayer.latin_text):
            results.append(
                SearchResult(
                    kind="custom_prayer",
                    id=prayer.id,
                    title=prayer.title,
                    excerpt=_excerpt(prayer.text, needle),
                    date=prayer.created_at[:10],
                )
            )

    return results[:limit]
