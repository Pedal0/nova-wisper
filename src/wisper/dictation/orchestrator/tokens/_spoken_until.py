from __future__ import annotations


def _spoken_until(tokens) -> float:
    """End of the last word: in a silence the model puts the final period at the end of the window."""
    words = [t for t in tokens if any(c.isalnum() for c in t[0])]
    return words[-1][1] + words[-1][2] if words else 0.0
