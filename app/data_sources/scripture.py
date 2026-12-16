"""Catholic Bible canon listing and cached Scripture passage lookup (bible-api.com)."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

logger = logging.getLogger(__name__)

_USER_AGENT = "CorAdCorCompanion/0.1 (+https://github.com/local/cor-ad-cor)"
_BIBLE_API_BASE = "https://bible-api.com"

# The 73-book Catholic canon: 46 Old Testament books (including the
# deuterocanonical books) and 27 New Testament books.
_CANON_GROUPS: dict[str, dict[str, tuple[str, ...]]] = {
    "Old Testament": {
        "Pentateuch": ("Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"),
        "Historical Books": (
            "Joshua",
            "Judges",
            "Ruth",
            "1 Samuel",
            "2 Samuel",
            "1 Kings",
            "2 Kings",
            "1 Chronicles",
            "2 Chronicles",
            "Ezra",
            "Nehemiah",
            "Tobit",
            "Judith",
            "Esther",
            "1 Maccabees",
            "2 Maccabees",
        ),
        "Wisdom Books": (
            "Job",
            "Psalms",
            "Proverbs",
            "Ecclesiastes",
            "Song of Songs",
            "Wisdom",
            "Sirach",
        ),
        "Prophets": (
            "Isaiah",
            "Jeremiah",
            "Lamentations",
            "Baruch",
            "Ezekiel",
            "Daniel",
            "Hosea",
            "Joel",
            "Amos",
            "Obadiah",
            "Jonah",
            "Micah",
            "Nahum",
            "Habakkuk",
            "Zephaniah",
            "Haggai",
            "Zechariah",
            "Malachi",
        ),
    },
    "New Testament": {
        "Gospels": ("Matthew", "Mark", "Luke", "John"),
        "Acts of the Apostles": ("Acts",),
        "Pauline Letters": (
            "Romans",
            "1 Corinthians",
            "2 Corinthians",
            "Galatians",
            "Ephesians",
            "Philippians",
            "Colossians",
            "1 Thessalonians",
            "2 Thessalonians",
            "1 Timothy",
            "2 Timothy",
            "Titus",
            "Philemon",
            "Hebrews",
        ),
        "Catholic Letters": (
            "James",
            "1 Peter",
            "2 Peter",
            "1 John",
            "2 John",
            "3 John",
            "Jude",
        ),
        "Revelation": ("Revelation",),
    },
}


@dataclass(frozen=True)
class BibleBook:
    """One book of the Catholic canon."""

    name: str
    testament: str
    group: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class ScriptureVerse:
    """One numbered verse inside a Scripture passage."""

    book: str
    chapter: int
    verse: int
    text: str


@dataclass(frozen=True)
class ScripturePassage:
    """A resolved Scripture passage, whether fetched live or served from cache."""

    reference: str
    text: str
    translation: str
    source: str  # live | cache
    fetched_at: str = ""
    verses: tuple[ScriptureVerse, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _parse_verses(raw_verses: object) -> tuple[ScriptureVerse, ...]:
    """Normalize bible-api verse objects into typed verses, skipping malformed entries."""
    if not isinstance(raw_verses, list):
        return ()
    verses: list[ScriptureVerse] = []
    for item in raw_verses:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        try:
            chapter = int(item.get("chapter") or 0)
            verse = int(item.get("verse") or 0)
        except (TypeError, ValueError):
            continue
        verses.append(
            ScriptureVerse(
                book=str(item.get("book_name") or "").strip(),
                chapter=chapter,
                verse=verse,
                text=text,
            )
        )
    return tuple(verses)


def canon_books() -> list[BibleBook]:
    """Return all 73 books of the Catholic canon in traditional order."""
    books: list[BibleBook] = []
    for testament, groups in _CANON_GROUPS.items():
        for group, names in groups.items():
            books.extend(BibleBook(name=name, testament=testament, group=group) for name in names)
    return books


def canon_summary() -> dict[str, Any]:
    """Return canon counts grouped by testament for the API/UI."""
    books = canon_books()
    old = [b for b in books if b.testament == "Old Testament"]
    new = [b for b in books if b.testament == "New Testament"]
    return {
        "total_books": len(books),
        "old_testament_books": len(old),
        "new_testament_books": len(new),
        "books": [b.to_dict() for b in books],
    }


_REFERENCE_SPLIT_RE = re.compile(r"^((?:[1-3]\s*)?[A-Za-z][A-Za-z0-9.\s]*?)\s+(\d.*)$")

# Irregular abbreviations that are not simple prefixes of the canonical name.
_IRREGULAR_ALIASES: dict[str, str] = {
    "jn": "John",
    "mt": "Matthew",
    "mk": "Mark",
    "lk": "Luke",
    "ps": "Psalms",
    "psalm": "Psalms",
    "gn": "Genesis",
    "dt": "Deuteronomy",
    "1sm": "1 Samuel",
    "2sm": "2 Samuel",
    "1kg": "1 Kings",
    "2kg": "2 Kings",
    "1chr": "1 Chronicles",
    "2chr": "2 Chronicles",
    "1cor": "1 Corinthians",
    "2cor": "2 Corinthians",
    "1thess": "1 Thessalonians",
    "2thess": "2 Thessalonians",
    "1tim": "1 Timothy",
    "2tim": "2 Timothy",
    "1pet": "1 Peter",
    "2pet": "2 Peter",
    "1jn": "1 John",
    "2jn": "2 John",
    "3jn": "3 John",
    "rev": "Revelation",
    "apoc": "Revelation",
    "eccl": "Ecclesiastes",
    "sir": "Sirach",
    "ecclus": "Sirach",
    "is": "Isaiah",
    "jer": "Jeremiah",
    "ez": "Ezekiel",
    "hos": "Hosea",
    "zeph": "Zephaniah",
    "zech": "Zechariah",
    "philm": "Philemon",
}


def _normalize_book_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def expand_book_abbreviation(reference: str) -> str:
    """Expand a common book abbreviation ('Jn 3:16', '1 Cor 13') into its canonical name."""
    match = _REFERENCE_SPLIT_RE.match(reference.strip())
    if not match:
        return reference
    book_part, rest = match.group(1).strip(), match.group(2)
    key = _normalize_book_key(book_part)
    if not key:
        return reference

    canonical = _IRREGULAR_ALIASES.get(key)
    if canonical is None:
        matches = [book.name for book in canon_books() if _normalize_book_key(book.name).startswith(key)]
        if len(matches) == 1:
            canonical = matches[0]
    if canonical is None:
        return reference
    return f"{canonical} {rest}"


def normalize_reference(reference: str) -> str:
    """Collapse whitespace, expand book abbreviations, and validate a Scripture reference."""
    cleaned = re.sub(r"\s+", " ", reference or "").strip()
    cleaned = expand_book_abbreviation(cleaned)
    if (
        len(cleaned) < 3
        or len(cleaned) > 120
        or not re.search(r"[A-Za-z]", cleaned)
        or not re.search(r"\d", cleaned)
    ):
        raise ValueError(
            "Enter a Scripture reference such as 'John 3:16', 'Psalm 23', or 'Romans 8:28-39'."
        )
    return cleaned


def _cache_path(cache_dir: Path, reference: str) -> Path:
    digest = hashlib.sha256(reference.lower().encode()).hexdigest()[:16]
    slug = re.sub(r"[^a-z0-9]+", "-", reference.lower()).strip("-")[:40]
    return cache_dir / f"{slug}-{digest}.json"


def _fetch_remote(reference: str, timeout: float = 8.0) -> dict[str, Any]:
    """Fetch a passage from bible-api.com (public-domain World English Bible by default)."""
    with httpx.Client(
        timeout=timeout,
        follow_redirects=True,
        headers={"User-Agent": _USER_AGENT},
    ) as client:
        response = client.get(f"{_BIBLE_API_BASE}/{quote(reference)}")
        if response.status_code == 404:
            raise ValueError(f"No Scripture passage found for '{reference}'.")
        response.raise_for_status()
        payload = response.json()
        return payload if isinstance(payload, dict) else {}


def lookup_passage(
    reference: str,
    *,
    cache_dir: Path,
    offline: bool = False,
    timeout: float = 8.0,
) -> ScripturePassage:
    """Resolve a Scripture reference from local cache or bible-api.com, caching each result."""
    normalized = normalize_reference(reference)
    path = _cache_path(cache_dir, normalized)

    if path.exists():
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
            # Legacy cache entries predate verse-level storage: refresh them once when online.
            if cached.get("verses") is not None or offline:
                return ScripturePassage(
                    reference=str(cached.get("reference") or normalized),
                    text=str(cached.get("text") or ""),
                    translation=str(cached.get("translation") or ""),
                    source="cache",
                    fetched_at=str(cached.get("fetched_at") or ""),
                    verses=_parse_verses(cached.get("verses")),
                )
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Ignoring unreadable Scripture cache %s: %s", path, exc)

    if offline:
        raise RuntimeError(
            f"'{normalized}' is not cached yet. Look it up once while online to pray it offline."
        )

    payload = _fetch_remote(normalized, timeout=timeout)
    text = str(payload.get("text") or "").strip()
    if not text:
        raise ValueError(f"No Scripture text returned for '{normalized}'.")

    passage = ScripturePassage(
        reference=str(payload.get("reference") or normalized),
        text=text,
        translation=str(payload.get("translation_name") or "World English Bible"),
        source="live",
        fetched_at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        verses=_parse_verses(payload.get("verses")),
    )
    cache_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "reference": passage.reference,
                "text": passage.text,
                "translation": passage.translation,
                "fetched_at": passage.fetched_at,
                "verses": [asdict(verse) for verse in passage.verses],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return passage
