from grok_research_agent.report_ko import summary_to_korean_markdown
from grok_research_agent.evaluate import evaluate_summary

SAMPLE = {
    "problem": "요약이 길다", "method": "청크 추출", "contributions": ["스키마 검증"],
    "datasets": [], "results": "오프라인 폴백 동작", "limitations": ["PDF 미지원"],
    "keywords": ["Grok", "요약"], "confidence": "low",
}

def test_korean_markdown():
    md = summary_to_korean_markdown(SAMPLE)
    assert "## 문제" in md and "스키마 검증" in md and "신뢰도: low" in md

def test_evaluate():
    result = evaluate_summary(SAMPLE)
    assert result["missing"] == ["datasets"]
    assert 0 < result["score"] < 1
