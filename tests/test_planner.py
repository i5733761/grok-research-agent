from grok_research_agent.planner import plan_questions
from grok_research_agent.citations import citation_supported
from grok_research_agent.sources import Source, dedupe_sources, rank_sources

def test_plan_questions():
    assert len(plan_questions("gradient descent")) == 5

def test_citation_supported():
    assert citation_supported("gradient descent loss", "gradient descent reduces loss")
    assert not citation_supported("unrelated claim", "gradient descent")

def test_sources_dedupe_rank():
    s = [Source("a", "https://x", 0.2), Source("c", "https://y", 0.5)]
    assert [x.title for x in rank_sources(dedupe_sources(s))] == ["c", "a"]
