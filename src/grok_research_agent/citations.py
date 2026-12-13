def citation_supported(claim: str, source_text: str) -> bool:
    """Simple check: key words of the claim appear in the source text."""
    words = [w for w in claim.split() if len(w) >= 2]
    if not words:
        return False
    hits = sum(1 for w in words if w in source_text)
    return hits / len(words) >= 0.5
