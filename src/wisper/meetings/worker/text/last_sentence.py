from __future__ import annotations


def last_sentence(words: list, origin: float) -> tuple[float, str]:
    """(start time, text) of the last sentence of timed words (" word", start, duration) decoded from `origin`.

    The final period of a window cut every 10 s is often a guess: the last sentence is always
    decoded again with the audio that follows, when the same voice carries on.
    """
    ends = [i for i, (word, *_) in enumerate(words[:-1]) if word.rstrip().endswith((".", "?", "!", "…"))]
    first = ends[-1] + 1 if ends else 0
    # From the end of the sentence before (no margin to guess), or from the start of the window.
    return origin + (words[first - 1][1] + words[first - 1][2] if first else 0.0), "".join(w for w, *_ in words[first:]).strip()
