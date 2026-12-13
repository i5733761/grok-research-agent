def plan_questions(topic: str) -> list[str]:
    topic = topic.strip()
    if not topic:
        raise ValueError("topic is required")
    return [
        f"{topic}은 무엇인가?",
        f"{topic}은 왜 필요한가?",
        f"{topic}의 핵심 원리는 무엇인가?",
        f"{topic}의 장점과 한계는 무엇인가?",
        f"{topic}을 공부한 뒤 다음 주제는 무엇인가?",
    ]
