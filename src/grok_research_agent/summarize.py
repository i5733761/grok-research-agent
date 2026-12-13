"""The pipeline: chunk, extract, synthesise, with honest fallbacks.

Three ways a run can degrade, all of them visible in the output:

* no client               -> every chunk goes through the heuristic extractor;
* a chunk's reply is junk -> that chunk falls back, and ``notes`` says which;
* the synthesis call fails -> the mechanical merge of the partials is kept.

Nothing here raises for a model problem, because a partial summary is more
useful to the caller than an exception. Only genuinely empty input raises.
"""

from __future__ import annotations

from typing import Any, Protocol

from . import offline, prompts
from .chunking import chunk_text
from .jsonutil import JsonExtractionError, parse_json_object
from .schema import Summary

DEFAULT_MAX_CHARS = 3500
DEFAULT_MAX_CHUNKS = 8
MAX_SYNTHESIS_ATTEMPTS = 2


class SupportsComplete(Protocol):
    model: str

    def complete(self, system: str, user: str) -> str:  # pragma: no cover - protocol
        ...


def _ask(client: SupportsComplete, user: str, attempts: int = MAX_SYNTHESIS_ATTEMPTS) -> dict[str, Any]:
    """Ask for one JSON object, retrying once when the reply cannot be parsed."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        prompt = user if attempt == 0 else user + prompts.RETRY_SUFFIX
        raw = client.complete(prompts.SYSTEM_PROMPT, prompt)
        try:
            return parse_json_object(raw)
        except JsonExtractionError as exc:
            last_error = exc
    raise last_error or JsonExtractionError("no reply")


def summarize_text(
    text: str,
    client: SupportsComplete | None = None,
    max_chars: int = DEFAULT_MAX_CHARS,
    max_chunks: int = DEFAULT_MAX_CHUNKS,
) -> dict[str, Any]:
    """Summarise ``text`` and return ``{"summary": {...}, "meta": {...}}``."""
    if not text or not text.strip():
        raise ValueError("nothing to summarise: the input text is empty")

    chunks = chunk_text(text, max_chars=max_chars)
    truncated = len(chunks) > max_chunks
    chunks = chunks[:max_chunks]

    fallback_notes: list[str] = []
    partials: list[Summary] = []

    for index, chunk in enumerate(chunks, start=1):
        if client is None:
            partials.append(offline.extract(chunk))
            continue
        try:
            data = _ask(client, prompts.chunk_prompt(chunk, index, len(chunks)))
            partials.append(Summary.from_dict(data))
        except Exception as exc:  # noqa: BLE001 - any model/transport failure degrades
            partials.append(offline.extract(chunk))
            fallback_notes.append(
                f"chunk {index}/{len(chunks)}: model reply rejected ({type(exc).__name__}), "
                "heuristic extraction used for that chunk"
            )

    summary = Summary.merge(partials)
    mode = "offline" if client is None else "model"

    if client is None:
        # A chunk has no line structure left, so the title is taken once from
        # the whole document rather than from each chunk.
        document_title = offline.guess_title(text)
        if document_title:
            summary.title = document_title

    if client is not None and len(partials) > 1:
        try:
            data = _ask(client, prompts.synthesis_prompt(partials))
            summary = Summary.from_dict(data)
        except Exception as exc:  # noqa: BLE001 - the merge already produced a summary
            fallback_notes.append(
                f"synthesis call failed ({type(exc).__name__}); partial summaries were merged mechanically"
            )

    if truncation_note := (f"input longer than {max_chunks} chunks was truncated" if truncated else ""):
        fallback_notes.append(truncation_note)

    if fallback_notes:
        summary.notes = " ".join(filter(None, [summary.notes, *fallback_notes]))

    return {
        "summary": summary.to_dict(),
        "meta": {
            "mode": mode,
            "model": getattr(client, "model", None),
            "chunks": len(chunks),
            "chunk_chars": max_chars,
            "truncated": truncated,
            "chars": len(text),
        },
    }
