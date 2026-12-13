from dataclasses import dataclass

@dataclass
class Source:
    title: str
    url: str
    reliability: float = 0.5

def rank_sources(sources: list[Source]) -> list[Source]:
    return sorted(sources, key=lambda s: s.reliability, reverse=True)

def dedupe_sources(sources: list[Source]) -> list[Source]:
    seen, out = set(), []
    for s in sources:
        if s.url not in seen:
            seen.add(s.url); out.append(s)
    return out
