"""Tests for the heuristic extractor, English and Korean."""

from __future__ import annotations

import unittest

from grok_research_agent.offline import extract

ENGLISH = """# Sparse Attention for Long-Context Retrieval

Long-context retrieval models are accurate but scale quadratically with sequence length.

We propose a sparsely gated attention block that selects key spans per query.

Results show that recall@10 improves by 4.1 points on long-document benchmarks.

A limitation is that we only evaluated on English documents.

In future work we plan to extend the gating to multilingual corpora.
"""

KOREAN = """# 경량 문서 분류기

기존 모델은 정확하지만 추론 비용이 큽니다.

우리는 증류 기반의 경량 분류기를 제안한다.

실험 결과 정확도가 2.3%p 향상되었다.

한계는 한국어 데이터만 평가했다는 점이다.

향후 다국어 데이터로 확장할 계획이다.
"""


class EnglishExtractionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.summary = extract(ENGLISH)

    def test_title_comes_from_the_first_heading(self) -> None:
        self.assertEqual(self.summary.title, "Sparse Attention for Long-Context Retrieval")

    def test_method_and_problem_are_filled(self) -> None:
        self.assertIn("sparsely gated attention", self.summary.method)
        self.assertTrue(self.summary.problem)

    def test_findings_keep_the_number(self) -> None:
        self.assertTrue(any("4.1 points" in item for item in self.summary.findings))

    def test_limitations_and_future_work(self) -> None:
        self.assertTrue(any("English documents" in item for item in self.summary.limitations))
        self.assertTrue(any("multilingual" in item for item in self.summary.future_work))

    def test_key_terms(self) -> None:
        self.assertTrue(self.summary.key_terms)
        self.assertLessEqual(len(self.summary.key_terms), 10)

    def test_confidence_is_low_and_says_why(self) -> None:
        self.assertEqual(self.summary.confidence, "low")
        self.assertIn("Heuristic mode", self.summary.notes)


class KoreanExtractionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.summary = extract(KOREAN)

    def test_method_sentence_is_picked(self) -> None:
        self.assertIn("제안", self.summary.method)

    def test_findings_keep_the_number(self) -> None:
        self.assertTrue(any("2.3%p" in item for item in self.summary.findings))

    def test_limitation_and_plan(self) -> None:
        self.assertTrue(any("한국어" in item for item in self.summary.limitations))
        self.assertTrue(self.summary.future_work)


class EmptyInputTests(unittest.TestCase):
    def test_blank_text_gives_an_empty_record(self) -> None:
        self.assertTrue(extract("   \n  ").is_empty())


if __name__ == "__main__":
    unittest.main()
