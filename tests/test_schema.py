"""Tests for the summary record: tolerant parsing, cleaning, merging."""

from __future__ import annotations

import unittest

from grok_research_agent.schema import MAX_ITEMS, Summary


class FromDictTests(unittest.TestCase):
    def test_full_record(self) -> None:
        summary = Summary.from_dict(
            {
                "title": "A Title",
                "problem": "A gap.",
                "method": "A method.",
                "findings": ["Recall improves by 4.1 points."],
                "limitations": ["English only."],
                "future_work": ["Multilingual."],
                "key_terms": ["recall"],
                "confidence": "medium",
                "notes": "",
            }
        )
        self.assertEqual(summary.title, "A Title")
        self.assertEqual(summary.confidence, "medium")
        self.assertEqual(summary.findings, ["Recall improves by 4.1 points."])

    def test_unknown_confidence_becomes_unknown(self) -> None:
        self.assertEqual(Summary.from_dict({"confidence": "very sure"}).confidence, "unknown")
        self.assertEqual(Summary.from_dict({}).confidence, "unknown")

    def test_scalar_where_list_expected(self) -> None:
        summary = Summary.from_dict({"findings": "One result; another result"})
        self.assertEqual(summary.findings, ["One result", "another result"])

    def test_list_where_scalar_expected(self) -> None:
        summary = Summary.from_dict({"problem": ["first", "second"]})
        self.assertEqual(summary.problem, "first; second")

    def test_whitespace_and_empties_are_dropped(self) -> None:
        summary = Summary.from_dict({"findings": ["  ", "  real   result ", None, ""]})
        self.assertEqual(summary.findings, ["real result"])

    def test_duplicates_are_collapsed(self) -> None:
        summary = Summary.from_dict({"key_terms": ["Recall", "recall", "F1"]})
        self.assertEqual(summary.key_terms, ["Recall", "F1"])

    def test_lists_are_capped(self) -> None:
        summary = Summary.from_dict({"findings": [f"result {i}" for i in range(40)]})
        self.assertEqual(len(summary.findings), MAX_ITEMS)

    def test_non_object_input_is_rejected(self) -> None:
        with self.assertRaises(TypeError):
            Summary.from_dict(["not", "an", "object"])

    def test_numbers_are_coerced(self) -> None:
        summary = Summary.from_dict({"title": 2024, "findings": [4.1]})
        self.assertEqual(summary.title, "2024")
        self.assertEqual(summary.findings, ["4.1"])


class MergeTests(unittest.TestCase):
    def test_lists_concatenate_in_order(self) -> None:
        first = Summary.from_dict({"findings": ["a", "b"]})
        second = Summary.from_dict({"findings": ["c"]})
        merged = Summary.merge([first, second])
        self.assertEqual(merged.findings, ["a", "b", "c"])

    def test_near_duplicates_are_dropped(self) -> None:
        first = Summary.from_dict({"findings": ["Recall improves by 4.1 points on long documents."]})
        second = Summary.from_dict(
            {"findings": ["Recall improves by 4.1 points on long documents.", "Memory falls to 38%."]}
        )
        merged = Summary.merge([first, second])
        self.assertEqual(merged.findings, ["Recall improves by 4.1 points on long documents.", "Memory falls to 38%."])

    def test_longest_scalar_wins(self) -> None:
        first = Summary.from_dict({"method": "short"})
        second = Summary.from_dict({"method": "a much longer description of the method"})
        self.assertEqual(Summary.merge([first, second]).method, "a much longer description of the method")

    def test_confidence_is_a_majority(self) -> None:
        parts = [Summary.from_dict({"confidence": "high"}), Summary.from_dict({"confidence": "high"}),
                 Summary.from_dict({"confidence": "low"})]
        self.assertEqual(Summary.merge(parts).confidence, "high")

    def test_notes_are_joined_once(self) -> None:
        note = "same note"
        parts = [Summary.from_dict({"notes": note}), Summary.from_dict({"notes": note})]
        self.assertEqual(Summary.merge(parts).notes, note)

    def test_merging_nothing_gives_an_empty_record(self) -> None:
        self.assertTrue(Summary.merge([]).is_empty())


if __name__ == "__main__":
    unittest.main()
