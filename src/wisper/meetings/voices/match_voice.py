from wisper.meetings.voices.normalized import normalized


def match_voice(vector, profiles: dict, model: str, threshold: float = .82, margin: float = .08) -> tuple[str | None, float]:
    query = normalized(vector)
    scores = []
    for key, profile in profiles.items():
        if profile.get("model") != model:
            continue
        try:
            refs = [normalized(v) for v in profile.get("embeddings", [])]
        except ValueError:
            continue
        if not refs or any(ref.shape != query.shape for ref in refs):
            continue
        scores.append((max(float(query @ ref) for ref in refs), key))
    scores.sort(reverse=True)
    if not scores:
        return None, 0.0
    score, key = scores[0]
    runner_up = scores[1][0] if len(scores) > 1 else -1.0
    return (key if score >= threshold and score - runner_up >= margin else None), score
