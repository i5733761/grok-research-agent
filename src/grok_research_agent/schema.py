"""The summary record and its rules.

The record exists so that every run of the agent has the same shape. Parsing is
tolerant on purpose: model output drifts, and a stray list where a string was
expected should not throw away an otherwise good summary. What comes out of
:meth:`Summary.from_dict` is always a valid record.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Mapping

SCALAR_FIELDS = ("title", "problem", "method", "notes")
LIST_FIELDS = ("findings", "limitations", "future_work", "key_terms")
CONFIDENCE_LEVELS = ("low", "medium", "high")

MAX_ITEMS = 12
MAX_SCALAR_CHARS = 1200
MAX_ITEM_CHARS = 400


def _clean_text(value: Any, limit: int) -> str:
    """Coerce anything to a trimmed single-space string of bounded length."""
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        value = "; ".join(_clean_text(item, limit) for item in value if item is not None)
    elif not isinstance(value, str):
        value = str(value)
    text = " ".join(value.split()).strip()
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text


def _clean_items(value: Any) -> list[str]:
    """Coerce anything to a list of distinct non-empty strings."""
    if value is None:
        return []
    if isinstance(value, str):
        candidates: Iterable[Any] = value.replace("\n", ";").split(";")
    elif isinstance(value, Mapping):
        candidates = list(value.values())
    elif isinstance(value, (list, tuple, set)):
        candidates = list(value)
    else:
        candidates = [value]

    items: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        text = _clean_text(candidate, MAX_ITEM_CHARS)
        if not text:
            continue
        key = text.casefold().strip(" .,;:")
        if key in seen:
            continue
        seen.add(key)
        items.append(text)
    return items


def _clean_confidence(value: Any) -> str:
    text = _clean_text(value, 20).casefold()
    return text if text in CONFIDENCE_LEVELS else "unknown"


@dataclass
class Summary:
    """One structured reading of a piece of text."""

    title: str = ""
    problem: str = ""
    method: str = ""
    findings: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    future_work: list[str] = field(default_factory=list)
    key_terms: list[str] = field(default_factory=list)
    confidence: str = "unknown"
    notes: str = ""

    # -- construction -----------------------------------------------------

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | Any) -> "Summary":
        """Build a valid record from loose input (usually parsed JSON)."""
        if not isinstance(data, Mapping):
            raise TypeError(f"expected a JSON object, got {type(data).__name__}")

        summary = cls(
            title=_clean_text(data.get("title"), MAX_SCALAR_CHARS),
            problem=_clean_text(data.get("problem"), MAX_SCALAR_CHARS),
            method=_clean_text(data.get("method"), MAX_SCALAR_CHARS),
            confidence=_clean_confidence(data.get("confidence")),
            notes=_clean_text(data.get("notes"), MAX_SCALAR_CHARS),
        )
        for name in LIST_FIELDS:
            setattr(summary, name, _clean_items(data.get(name))[:MAX_ITEMS])
        return summary

    @classmethod
    def empty(cls) -> "Summary":
        return cls()

    # -- output -----------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def is_empty(self) -> bool:
        return not any(
            [self.title, self.problem, self.method, self.notes, *[getattr(self, n) for n in LIST_FIELDS]]
        )

    # -- combination ------------------------------------------------------

    @classmethod
    def merge(cls, summaries: Iterable["Summary"]) -> "Summary":
        """Merge partial summaries into one, keeping first-seen order."""
        parts = [s for s in summaries if s is not None]
        if not parts:
            return cls.empty()

        merged = cls(
            title=_longest(parts, "title"),
            problem=_longest(parts, "problem"),
            method=_longest(parts, "method"),
            confidence=_resolve_confidence([s.confidence for s in parts]),
            notes=_join_notes([s.notes for s in parts]),
        )
        for name in LIST_FIELDS:
            merged_items: list[str] = []
            for part in parts:
                for item in getattr(part, name):
                    if not _is_near_duplicate(item, merged_items):
                        merged_items.append(item)
            setattr(merged, name, merged_items[:MAX_ITEMS])
        return merged


def _longest(parts: Iterable[Summary], name: str) -> str:
    """The most informative scalar: the longest non-empty candidate."""
    best = ""
    for part in parts:
        value = getattr(part, name)
        if len(value) > len(best):
            best = value
    return best


def _join_notes(notes: Iterable[str]) -> str:
    seen: list[str] = []
    for note in notes:
        note = note.strip()
        if note and note not in seen:
            seen.append(note)
    return " ".join(seen)[:MAX_SCALAR_CHARS]


def _is_near_duplicate(item: str, existing: Iterable[str]) -> bool:
    """Same statement in different clothes: equal, or one fully inside another."""
    key = item.casefold().strip(" .,;:")
    if not key:
        return True
    for other in existing:
        other_key = other.casefold().strip(" .,;:")
        if key == other_key:
            return True
        if len(key) >= 24 and (key in other_key or other_key in key):
            return True
    return False


def _resolve_confidence(levels: Iterable[str]) -> str:
    """Merged confidence: majority, ordered low < medium < high."""
    counts = {level: 0 for level in CONFIDENCE_LEVELS}
    for level in levels:
        if level in counts:
            counts[level] += 1
    if not any(counts.values()):
        return "unknown"
    return max(CONFIDENCE_LEVELS, key=lambda level: counts[level])
