from __future__ import annotations

import re


def trim_context(previous: str, text: str) -> str:
    old, new = previous.split(), text.split()
    clean = lambda word: re.sub(r"[^\w]", "", word).casefold()
    for count in range(min(12, len(old), len(new)), 1, -1):
        if [clean(w) for w in old[-count:]] == [clean(w) for w in new[:count]]:
            return " ".join(new[count:])
    return text
