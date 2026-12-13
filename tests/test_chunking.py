"""Tests for sentence-aware chunking."""

from __future__ import annotations

import unittest

from grok_research_agent.chunking import MIN_CHUNK_CHARS, chunk_text, split_sentences


def sample(sentence_count: int) -> str:
    return " ".join(f"Sentence {i} explains part of the method." for i in range(sentence_count))


class SplitSentencesTests(unittest.TestCase):
    def test_splits_on_terminators(self) -> None:
        sentences = split_sentences("First one. Second one! Third one?")
        self.assertEqual(sentences, ["First one.", "Second one!", "Third one?"])

    def test_paragraph_break_is_a_boundary(self) -> None:
        sentences = split_sentences("No stop here\n\nbut a new block. Done.")
        self.assertEqual(sentences, ["No stop here", "but a new block.", "Done."])

    def test_blank_text(self) -> None:
        self.assertEqual(split_sentences("   \n\n  "), [])


class ChunkTextTests(unittest.TestCase):
    def test_respects_the_character_budget(self) -> None:
        chunks = chunk_text(sample(120), max_chars=400)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 400)

    def test_every_sentence_survives(self) -> None:
        text = sample(30)
        joined = " ".join(chunk_text(text, max_chars=300))
        for number in range(30):
            self.assertIn(f"Sentence {number} explains", joined)

    def test_overlap_repeats_the_last_sentence(self) -> None:
        chunks = chunk_text(sample(40), max_chars=300, overlap=1)
        self.assertGreater(len(chunks), 1)
        last_sentence_of_first = split_sentences(chunks[0])[-1]
        self.assertTrue(chunks[1].startswith(last_sentence_of_first))

    def test_overlap_can_be_switched_off(self) -> None:
        chunks = chunk_text(sample(40), max_chars=300, overlap=0)
        self.assertGreater(len(chunks), 1)
        first_words = split_sentences(chunks[1])[0]
        self.assertNotIn(first_words, split_sentences(chunks[0])[-1:])

    def test_long_sentence_is_split_to_fit(self) -> None:
        text = "word " * 500
        for chunk in chunk_text(text, max_chars=MIN_CHUNK_CHARS):
            self.assertLessEqual(len(chunk), MIN_CHUNK_CHARS)

    def test_empty_text_has_no_chunks(self) -> None:
        self.assertEqual(chunk_text("   "), [])

    def test_rejects_a_meaningless_budget(self) -> None:
        with self.assertRaises(ValueError):
            chunk_text("text", max_chars=10)
        with self.assertRaises(ValueError):
            chunk_text("text", max_chars=400, overlap=-1)


if __name__ == "__main__":
    unittest.main()
