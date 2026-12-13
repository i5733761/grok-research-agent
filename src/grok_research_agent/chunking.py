"""Sentence-aware chunking.

A paper section is cut on sentence and paragraph boundaries, packed up to a
character budget, and given one sentence of overlap so a claim that straddles a
boundary keeps its context in both chunks. Nothing here needs a tokenizer: the
budget is in characters, which is a crude proxy for tokens but a predictable
one, and it keeps the tool dependency-free.
"""

from __future__ import annotations

import re

MIN_CHUNK_CHARS = 200

_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")
# A sentence ends at . ! ? or a Korean sentence-final form followed by space.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|(?<=[.!?]['\")\]])\s+")


def split_sentences(text: str) -> list[str]:
    """Split into sentences, treating paragraph breaks as hard boundaries."""
    sentences: list[str] = []
    for block in _PARAGRAPH_SPLIT.split(text.strip()):
        collapsed = " ".join(block.split())
        if not collapsed:
            continue
        for piece in _SENTENCE_SPLIT.split(collapsed):
            piece = piece.strip()
            if piece:
                sentences.append(piece)
    return sentences


def _hard_split(sentence: str, max_chars: int) -> list[str]:
    """Break a single over-long sentence into pieces that fit the budget."""
    if len(sentence) <= max_chars:
        return [sentence]
    pieces: list[str] = []
    start = 0
    while start < len(sentence):
        end = min(start + max_chars, len(sentence))
        if end < len(sentence):
            # Prefer breaking at the last space so words stay whole.
            space = sentence.rfind(" ", start + max_chars // 2, end)
            if space > start:
                end = space
        piece = sentence[start:end].strip()
        if piece:
            pieces.append(piece)
        start = end
    return pieces


def _join(sentences: list[str]) -> str:
    return " ".join(sentences)


def chunk_text(text: str, max_chars: int = 3500, overlap: int = 1) -> list[str]:
    """Pack ``text`` into chunks of at most ``max_chars`` characters.

    ``overlap`` is how many trailing sentences of a chunk are repeated at the
    start of the next one. Overlap is dropped when it would not leave room for
    new text, so the size limit always holds.
    """
    if max_chars < MIN_CHUNK_CHARS:
        raise ValueError(f"max_chars must be at least {MIN_CHUNK_CHARS}")
    if overlap < 0:
        raise ValueError("overlap must not be negative")

    sentences = split_sentences(text)
    if not sentences:
        return []

    chunks: list[str] = []
    current: list[str] = []

    for sentence in sentences:
        for piece in _hard_split(sentence, max_chars):
            if current and len(_join(current + [piece])) > max_chars:
                chunks.append(_join(current))
                tail = current[-overlap:] if overlap else []
                if not tail or len(_join(tail + [piece])) > max_chars:
                    tail = []
                current = list(tail)
            current.append(piece)
        # A single sentence equal to the budget is appended above; flush it so
        # the next sentence starts a new chunk instead of growing this one.
        if len(_join(current)) >= max_chars:
            chunks.append(_join(current))
            current = []

    if current:
        chunks.append(_join(current))
    return chunks
