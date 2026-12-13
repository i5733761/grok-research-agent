"""Tests for the pipeline, driven by a stub client (no network)."""

from __future__ import annotations

import json
import unittest

from grok_research_agent.summarize import summarize_text

GOOD_REPLY = json.dumps(
    {
        "title": "Sparse Attention",
        "problem": "Long-context retrieval is quadratic.",
        "method": "A sparsely gated attention block.",
        "findings": ["Recall@10 improves by 4.1 points."],
        "limitations": [],
        "future_work": [],
        "key_terms": ["attention"],
        "confidence": "high",
        "notes": "",
    }
)

LONG_TEXT = " ".join(
    f"Paragraph {i} says results show an improvement of {i} percent." for i in range(60)
)


class StubClient:
    """Records prompts and returns scripted replies."""

    model = "stub-model"

    def __init__(self, replies: list[str] | None = None) -> None:
        self.replies = list(replies or [])
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if self.replies:
            return self.replies.pop(0)
        return GOOD_REPLY


class OfflineTests(unittest.TestCase):
    def test_offline_run_needs_no_client(self) -> None:
        result = summarize_text("We propose a method. Results show a gain.", client=None)
        self.assertEqual(result["meta"]["mode"], "offline")
        self.assertIsNone(result["meta"]["model"])
        self.assertEqual(result["summary"]["confidence"], "low")

    def test_empty_input_raises(self) -> None:
        with self.assertRaises(ValueError):
            summarize_text("   ", client=None)


class ModelRunTests(unittest.TestCase):
    def test_single_chunk_uses_one_call(self) -> None:
        client = StubClient()
        result = summarize_text("We propose a method. Results show a gain of 3 points.", client=client)
        self.assertEqual(result["meta"]["mode"], "model")
        self.assertEqual(result["meta"]["model"], "stub-model")
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(result["summary"]["findings"], ["Recall@10 improves by 4.1 points."])

    def test_many_chunks_add_one_synthesis_call(self) -> None:
        client = StubClient()
        result = summarize_text(LONG_TEXT, client=client, max_chars=400, max_chunks=20)
        self.assertGreater(result["meta"]["chunks"], 1)
        self.assertEqual(len(client.calls), result["meta"]["chunks"] + 1)
        self.assertIn("Merge them into a single summary", client.calls[-1][1])

    def test_truncation_is_flagged(self) -> None:
        client = StubClient()
        result = summarize_text(LONG_TEXT, client=client, max_chars=400, max_chunks=2)
        self.assertTrue(result["meta"]["truncated"])
        self.assertEqual(result["meta"]["chunks"], 2)
        self.assertIn("truncated", result["summary"]["notes"])

    def test_broken_reply_falls_back_per_chunk(self) -> None:
        client = StubClient(["not json at all", "still not json"])
        result = summarize_text("We propose a method. Results show a gain.", client=client)
        self.assertEqual(len(client.calls), 2)  # one retry, then the fallback
        self.assertIn("heuristic extraction used", result["summary"]["notes"])
        self.assertTrue(result["summary"]["findings"] or result["summary"]["method"])

    def test_failed_synthesis_keeps_the_merge(self) -> None:
        # Two good chunk replies, then a junk synthesis reply (and its retry).
        client = StubClient([GOOD_REPLY, GOOD_REPLY, "junk", "junk"])
        result = summarize_text(LONG_TEXT, client=client, max_chars=400, max_chunks=2)
        self.assertIn("synthesis call failed", result["summary"]["notes"])
        self.assertEqual(result["summary"]["findings"], ["Recall@10 improves by 4.1 points."])


if __name__ == "__main__":
    unittest.main()
