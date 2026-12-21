from __future__ import annotations

def _words(text: str, chunks: list[dict]) -> list[tuple[str, float, float]] | None:
    """Timed words, with the untimed punctuation-only ones (French " ?") glued to the word before.

    None if a real word went untimed (Chinese and Japanese are timed per token): split at pauses instead.
    """
    words, timed = [], iter(chunks)
    for word in text.split():
        if any(c.isalnum() for c in word):
            chunk = next(timed, None)
            if chunk is None or chunk["text"] != word:
                return None
            start, end = chunk["timestamp"]
            words.append((" " + word, start, end - start))
        elif words:
            words[-1] = (words[-1][0] + " " + word,) + words[-1][1:]
    return words
