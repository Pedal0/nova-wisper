from __future__ import annotations


def _discard_before(self, start: int) -> None:
    remaining = max(0, start - self._discarded)
    count = 0
    for frame in self._frames:
        if remaining < frame.size:
            break
        remaining -= frame.size
        self._discarded += frame.size
        count += 1
    del self._frames[:count]
    if remaining and self._frames:
        self._frames[0] = self._frames[0][remaining:].copy()
        self._discarded += remaining
