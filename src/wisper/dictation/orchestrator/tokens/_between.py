from __future__ import annotations


def _between(last, nxt) -> float:
    """Cut time between two tokens (token, start, duration)."""
    # Word-start timestamps land ~0.1-0.3 s before the sound (measured): never cut after them.
    middle = (last[1] + last[2] + nxt[1]) / 2
    return max(last[1], min(middle, nxt[1] - .1))
