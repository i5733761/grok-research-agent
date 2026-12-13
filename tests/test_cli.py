"""Tests for the command line interface."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from grok_research_agent.cli import main


def run(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.source = self.dir / "paper.md"
        self.source.write_text(
            "We propose a small model. Results show a gain of 5 percent.\n"
            "A limitation is that it was tested once.",
            encoding="utf-8",
        )

    def test_offline_run_prints_json(self) -> None:
        code, out, err = run(["--input", str(self.source), "--offline"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["meta"]["mode"], "offline")
        self.assertEqual(payload["summary"]["confidence"], "low")
        self.assertIn("heuristic", err)

    def test_out_file_is_written(self) -> None:
        target = self.dir / "summary.json"
        code, out, err = run(["--input", str(self.source), "--offline", "--out", str(target)])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertIn("wrote", err)
        self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["meta"]["mode"], "offline")

    def test_quiet_silences_status_messages(self) -> None:
        code, _out, err = run(["--input", str(self.source), "--offline", "--quiet"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")

    def test_missing_file_exits_one(self) -> None:
        code, out, err = run(["--input", str(self.dir / "nope.md")])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("cannot read", err)

    def test_empty_file_exits_one(self) -> None:
        empty = self.dir / "empty.md"
        empty.write_text("   \n", encoding="utf-8")
        code, _out, err = run(["--input", str(empty), "--offline"])
        self.assertEqual(code, 1)
        self.assertIn("no text", err)

    def test_without_a_key_it_does_not_call_out(self) -> None:
        saved = os.environ.pop("XAI_API_KEY", None)
        try:
            code, out, err = run(["--input", str(self.source)])
        finally:
            if saved is not None:
                os.environ["XAI_API_KEY"] = saved
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["meta"]["mode"], "offline")
        self.assertIn("no XAI_API_KEY", err)


if __name__ == "__main__":
    unittest.main()
