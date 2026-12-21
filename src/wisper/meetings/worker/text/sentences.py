from __future__ import annotations

from wisper.meetings.worker.constants import _SENTENCE_END


def sentences(words: list) -> list:
    groups = [[]]
    for word in words:
        groups[-1].append(word)
        if word[0].rstrip().endswith(_SENTENCE_END):
            groups.append([])
    return [group for group in groups if group]
