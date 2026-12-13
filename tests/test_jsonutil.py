"""Tests for pulling a JSON object out of a chat reply."""

from __future__ import annotations

import unittest

from grok_research_agent.jsonutil import JsonExtractionError, parse_json_object


class ParseJsonObjectTests(unittest.TestCase):
    def test_plain_object(self) -> None:
        self.assertEqual(parse_json_object('{"title": "T"}'), {"title": "T"})

    def test_fenced_object(self) -> None:
        reply = '```json\n{"title": "T", "findings": ["a"]}\n```'
        self.assertEqual(parse_json_object(reply)["findings"], ["a"])

    def test_object_after_an_intro_sentence(self) -> None:
        reply = 'Here is the summary:\n{"title": "T"}\nHope that helps.'
        self.assertEqual(parse_json_object(reply), {"title": "T"})

    def test_braces_inside_strings_do_not_confuse_it(self) -> None:
        reply = '```\n{"notes": "a } inside a string"}\n```'
        self.assertEqual(parse_json_object(reply)["notes"], "a } inside a string")

    def test_empty_reply(self) -> None:
        for reply in ("", "   ", "no json here at all"):
            with self.assertRaises(JsonExtractionError):
                parse_json_object(reply)

    def test_unclosed_object(self) -> None:
        with self.assertRaises(JsonExtractionError):
            parse_json_object('{"title": "T"')

    def test_list_is_not_accepted(self) -> None:
        with self.assertRaises(JsonExtractionError):
            parse_json_object("[1, 2, 3]")


if __name__ == "__main__":
    unittest.main()
