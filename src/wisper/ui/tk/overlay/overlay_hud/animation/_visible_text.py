from __future__ import annotations


def _visible_text(self, text: str) -> str:
    """Truncates from the start with '…' if text exceeds available width."""
    if not self._font or not text:
        return text
    if self._font.measure(text) <= self._text_max_w:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        middle = (lo + hi) // 2
        if self._font.measure("…" + text[middle:]) > self._text_max_w:
            lo = middle + 1
        else:
            hi = middle
    return "…" + text[lo:]
