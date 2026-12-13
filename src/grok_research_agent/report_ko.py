def summary_to_korean_markdown(summary: dict) -> str:
    """Convert structured paper summary JSON to a Korean markdown draft."""
    def section(title, key):
        value = summary.get(key, "")
        if isinstance(value, list):
            body = "\n".join(f"- {v}" for v in value) if value else "- 없음"
        else:
            body = str(value) if value else "없음"
        return f"## {title}\n{body}\n"
    parts = ["# 논문 요약\n"]
    parts.append(section("문제", "problem"))
    parts.append(section("방법", "method"))
    parts.append(section("기여", "contributions"))
    parts.append(section("데이터셋", "datasets"))
    parts.append(section("결과", "results"))
    parts.append(section("한계", "limitations"))
    keywords = summary.get("keywords") or []
    parts.append("## 키워드\n" + (", ".join(keywords) if keywords else "없음") + "\n")
    parts.append(f"신뢰도: {summary.get('confidence', 'unknown')}\n")
    return "\n".join(parts)
