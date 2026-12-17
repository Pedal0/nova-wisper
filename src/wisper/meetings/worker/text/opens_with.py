from __future__ import annotations

import re


def opens_with(words: list, text: str) -> bool:
    """The new decode starts with the sentence it takes over (else nothing moves)."""
    heard, wanted = (re.findall(r"\w+", t.casefold()) for t in ("".join(w for w, *_ in words), text))
    count = min(2, len(wanted))
    return count > 0 and heard[:count] == wanted[:count]
