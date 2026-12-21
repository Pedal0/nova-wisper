from __future__ import annotations

from wisper.meetings.worker.constants import WINDOW, _SENTENCE_END


def commit_point(words: list, length: float, closed: bool):
    """(word count, seconds) to commit from a passage decoded with word times; seconds None: wait for more audio.

    As in dictation, the open sentence at the end is decoded again with the audio that follows,
    unless the passage is closed. A full window without a sentence end is cut at its widest pause.
    """
    full = length >= WINDOW - .01
    ends = [i for i, (word, *_) in enumerate(words[:-1]) if word.rstrip().endswith(_SENTENCE_END)]
    if closed or not ends and full and len(words) < 2:
        return len(words), length
    if ends:
        i = ends[-1]
    elif not full:
        return 0, None
    else:
        i = max(range(len(words) - 1), key=lambda i: words[i + 1][1] - words[i][1] - words[i][2])
    return i + 1, (words[i][1] + words[i][2] + words[i + 1][1]) / 2
