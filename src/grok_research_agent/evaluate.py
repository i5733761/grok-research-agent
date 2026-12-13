REQUIRED_FIELDS = ["problem", "method", "contributions", "datasets", "results", "limitations", "keywords", "confidence"]

def evaluate_summary(summary: dict) -> dict:
    present = [f for f in REQUIRED_FIELDS if summary.get(f)]
    missing = [f for f in REQUIRED_FIELDS if not summary.get(f)]
    return {
        "score": round(len(present) / len(REQUIRED_FIELDS), 3),
        "present": present,
        "missing": missing,
    }
