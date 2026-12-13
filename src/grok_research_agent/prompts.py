"""Prompts and the schema hint.

The schema is described in the user message as well as enforced in code, because
a model that knows the exact keys drifts less. Instructions stay short and
literal: no persona, no examples that could leak into the output.
"""

from __future__ import annotations

from typing import Iterable

from .schema import Summary

SYSTEM_PROMPT = (
    "You read research text carefully and report what it actually says. "
    "You never invent figures, names, or citations that are not in the text. "
    "When the text does not cover something, you say \"not stated\". "
    "You answer with one JSON object and nothing else."
)

SCHEMA_HINT = """\
Reply with exactly one JSON object using these keys:
{
  "title": string — the paper or note title if present, else a short descriptive title,
  "problem": string — the question or gap the work addresses, 1-2 sentences,
  "method": string — how the work addresses it, 1-3 sentences,
  "findings": array of strings — concrete results, at most 8, keep the numbers exactly as given,
  "limitations": array of strings — stated or clearly implied limits, at most 6,
  "future_work": array of strings — next steps the text mentions, at most 6,
  "key_terms": array of strings — the terms a reader should know, at most 10,
  "confidence": one of "low", "medium", "high" — how well the text supports this summary,
  "notes": string — anything a reader should be warned about, e.g. missing evaluation or unclear claims
}
Use "not stated" for a text field you cannot fill, and [] for a list field. No markdown, no comments."""


def chunk_prompt(text: str, index: int, total: int) -> str:
    """Prompt for one chunk of a longer input."""
    return (
        f"Text {index} of {total} from a longer document. Summarise only this part.\n\n"
        f"{SCHEMA_HINT}\n\n"
        f"--- BEGIN TEXT ---\n{text}\n--- END TEXT ---"
    )


def synthesis_prompt(partials: Iterable[Summary]) -> str:
    """Prompt that folds partial summaries into one, without new claims."""
    blocks = []
    for number, partial in enumerate(partials, start=1):
        blocks.append(f"Partial summary {number}:\n{partial.to_json(indent=2)}")
    return (
        "These partial summaries all describe one document. Merge them into a single summary.\n"
        "Keep only claims that appear in the partials, drop duplicates, and do not add new facts. "
        "Prefer the more specific wording when two items overlap. Preserve exact numbers.\n\n"
        f"{SCHEMA_HINT}\n\n" + "\n\n".join(blocks)
    )


RETRY_SUFFIX = (
    "\n\nYour previous reply could not be parsed. Reply with the JSON object only, "
    "no explanation and no code fence."
)
