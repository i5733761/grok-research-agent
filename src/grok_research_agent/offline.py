"""Dependency-free heuristic extractor.

This is the floor the tool stands on when no model is available: pick the
sentences that carry cue phrases for each field, and give a keyword list. It is
crude on purpose — one small function per decision, no tokenizer, no model
file — and it labels its own output ``confidence: low`` so a reader is never
misled about where the text came from.

Cues are given in English and Korean, since both are common inputs here.
"""

from __future__ import annotations

import re

from .chunking import split_sentences
from .schema import Summary

CUES: dict[str, tuple[str, ...]] = {
    "problem": (
        "we address",
        "this paper addresses",
        "the problem",
        "problem",
        "challenge",
        "however",
        "motivation",
        "remains difficult",
        "한계",
        "문제",
        "어려움",
        "과제",
    ),
    "method": (
        "we propose",
        "we introduce",
        "we present",
        "we describe",
        "our approach",
        "we train",
        "we fine-tune",
        "architecture",
        "algorithm",
        "dataset of",
        "제안",
        "방법",
        "접근",
        "구현",
    ),
    "findings": (
        "we find",
        "we show",
        "results show",
        "results indicate",
        "outperform",
        "improve",
        "improv",
        "achiev",
        "accuracy",
        "recall",
        "f1",
        "reduc",
        "%",
        "결과",
        "향상",
        "개선",
        "달성",
    ),
    "limitations": (
        "limitation",
        "we do not",
        "does not",
        "only evaluated",
        "future work is needed",
        "constrain",
        "fail",
        "weakness",
        "한계",
        "부족",
        "미흡",
    ),
    "future_work": (
        "future work",
        "in future",
        "next step",
        "we plan",
        "we leave",
        "remains open",
        "향후",
        "추후",
        "다음 단계",
        "계획",
    ),
}

CATEGORY_LIMITS = {
    "findings": 4,
    "limitations": 3,
    "future_work": 3,
}

MAX_SENTENCE_CHARS = 320

_ACRONYM = re.compile(r"\b[A-Z][A-Z0-9]{1,5}\b")
_WORD = re.compile(r"[A-Za-z]{4,}|[가-힣]{2,}")

STOPWORDS = {
    "this", "that", "these", "those", "with", "from", "were", "have", "been", "which",
    "their", "there", "would", "could", "should", "about", "paper", "study", "using",
    "based", "also", "into", "more", "than", "such", "between", "however", "results",
    "propose", "proposed", "present", "shown", "show", "used", "use", "data", "model",
    "models", "method", "methods", "and", "the", "for", "are", "was", "our", "not",
    "그리고", "그러나", "또한", "대한", "위한", "있는", "하는", "하였다", "있습니다", "합니다",
}

ACRONYM_STOPWORDS = {"THE", "AND", "FOR", "WITH", "USE", "NOT", "ARE", "WAS", "THIS", "THAT"}


def _trim(sentence: str) -> str:
    if len(sentence) <= MAX_SENTENCE_CHARS:
        return sentence
    return sentence[: MAX_SENTENCE_CHARS - 3].rstrip() + "..."


def _pick(sentences: list[str], cues: tuple[str, ...], limit: int) -> list[str]:
    """Sentences containing a cue, in document order, deduplicated."""
    picked: list[str] = []
    seen: set[str] = set()
    for sentence in sentences:
        lowered = sentence.casefold()
        if not any(cue in lowered for cue in cues):
            continue
        key = lowered.strip(" .,;:")
        if key in seen:
            continue
        seen.add(key)
        picked.append(_trim(sentence))
        if len(picked) >= limit:
            break
    return picked


def guess_title(text: str) -> str:
    """First meaningful line, with markdown decoration removed."""
    for line in text.splitlines():
        cleaned = line.strip().lstrip("#").strip().strip("*_`\"'")
        if len(cleaned) >= 3:
            return _trim(cleaned)
    return ""


def _key_terms(text: str, limit: int = 10) -> list[str]:
    """Acronyms plus frequent content words, in order of strength."""
    terms: list[str] = []
    seen: set[str] = set()

    for match in _ACRONYM.finditer(text):
        term = match.group(0)
        if term in ACRONYM_STOPWORDS:
            continue
        key = term.casefold()
        if key in seen:
            continue
        seen.add(key)
        terms.append(term)
        if len(terms) >= limit:
            return terms

    counts: dict[str, int] = {}
    surface: dict[str, str] = {}
    for match in _WORD.finditer(text):
        word = match.group(0)
        key = word.casefold()
        if key in STOPWORDS or len(word) < 4:
            continue
        counts[key] = counts.get(key, 0) + 1
        surface.setdefault(key, word)
    for key, _count in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])):
        if len(terms) >= limit:
            break
        if key in seen:
            continue
        seen.add(key)
        terms.append(surface[key])
    return terms


def extract(text: str) -> Summary:
    """Build a ``Summary`` from cue phrases alone."""
    stripped = text.strip()
    if not stripped:
        return Summary.empty()

    sentences = split_sentences(stripped) or [stripped]
    title = guess_title(stripped)
    problem = _pick(sentences, CUES["problem"], 1)
    if not problem:
        # No cue phrase: the opening sentence that is not the heading usually
        # states the setting the work is about.
        body = [s for s in sentences if not s.startswith("#") and s != title]
        problem = [_trim(body[0])] if body else []
    method = _pick(sentences, CUES["method"], 1)

    return Summary(
        title=title,
        problem=problem[0] if problem else "",
        method=method[0] if method else "",
        findings=_pick(sentences, CUES["findings"], CATEGORY_LIMITS["findings"]),
        limitations=_pick(sentences, CUES["limitations"], CATEGORY_LIMITS["limitations"]),
        future_work=_pick(sentences, CUES["future_work"], CATEGORY_LIMITS["future_work"]),
        key_terms=_key_terms(stripped),
        confidence="low",
        notes=(
            "Heuristic mode: fields were selected by cue phrase, not written by a model. "
            "Set XAI_API_KEY and drop --offline for a model summary."
        ),
    )
