"""Pull one JSON object out of a model reply.

Chat models like to wrap JSON in code fences or introduce it with a sentence.
This module finds the first balanced object and parses that, rather than
insisting on a byte-exact reply.
"""

from __future__ import annotations

import json
from typing import Any


class JsonExtractionError(ValueError):
    """The reply did not contain a parsable JSON object."""


def _strip_fences(text: str) -> str:
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped
    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    body = "\n".join(lines).strip()
    return body[4:].strip() if body[:4].casefold() == "json" else body


def _balanced_slice(text: str) -> str:
    start = text.find("{")
    if start == -1:
        raise JsonExtractionError("no JSON object in reply")
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise JsonExtractionError("JSON object in reply is not closed")


def parse_json_object(text: str) -> dict[str, Any]:
    """Return the first JSON object found in ``text``."""
    if not text or not text.strip():
        raise JsonExtractionError("empty reply")
    body = _strip_fences(text)
    for candidate in (body, _balanced_slice(body)):
        try:
            value = json.loads(candidate)
        except (json.JSONDecodeError, JsonExtractionError):
            continue
        if isinstance(value, dict):
            return value
        raise JsonExtractionError(f"reply is a JSON {type(value).__name__}, not an object")
    raise JsonExtractionError("reply is not valid JSON")
