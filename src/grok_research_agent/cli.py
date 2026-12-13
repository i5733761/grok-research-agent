"""Command line entry point.

Exit codes are part of the interface: 0 success, 1 unusable input, 2 bad flags
(argparse's own code). Messages go to stderr, the JSON to stdout, so the tool
pipes cleanly.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .client import from_env
from .summarize import DEFAULT_MAX_CHARS, DEFAULT_MAX_CHUNKS, summarize_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gra",
        description="Summarise a paper or research notes into one structured JSON summary.",
    )
    parser.add_argument("--input", required=True, help="text or markdown file, or - for stdin")
    parser.add_argument("--out", help="write the JSON here instead of stdout")
    parser.add_argument("--offline", action="store_true", help="never call the API")
    parser.add_argument("--model", help="model id (default: $XAI_MODEL or grok-4)")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS, help="characters per chunk")
    parser.add_argument("--max-chunks", type=int, default=DEFAULT_MAX_CHUNKS, help="chunks to read")
    parser.add_argument("--quiet", action="store_true", help="suppress status messages on stderr")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _read_input(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def _say(message: str, quiet: bool) -> None:
    if not quiet:
        print(message, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        text = _read_input(args.input)
    except OSError as exc:
        print(f"error: cannot read {args.input}: {exc.strerror or exc}", file=sys.stderr)
        return 1

    if not text.strip():
        print(f"error: {args.input} has no text", file=sys.stderr)
        return 1

    client = None if args.offline else from_env(args.model)
    if client is None:
        _say("note: no XAI_API_KEY, running in heuristic mode", args.quiet)

    try:
        result = summarize_text(
            text,
            client=client,
            max_chars=args.max_chars,
            max_chunks=args.max_chunks,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        try:
            Path(args.out).write_text(payload + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"error: cannot write {args.out}: {exc.strerror or exc}", file=sys.stderr)
            return 1
        _say(f"wrote {args.out} ({result['meta']['mode']}, {result['meta']['chunks']} chunk(s))", args.quiet)
    else:
        print(payload)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
