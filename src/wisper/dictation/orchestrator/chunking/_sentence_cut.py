from __future__ import annotations

from wisper.dictation.orchestrator.constants import _MIN_REST_SEC, _SENTENCE_END, _STABLE_TAIL_SEC
from wisper.dictation.orchestrator.tokens._between import _between
from wisper.dictation.orchestrator.tokens._joined import _joined
from wisper.dictation.orchestrator.tokens._spoken_until import _spoken_until


def _sentence_cut(self, tokens, seconds: float) -> tuple[int, float] | None:
    """(tokens to commit, cut time) after the last settled sentence end."""
    for i in range(len(tokens) - 2, -1, -1):
        if not tokens[i][0].rstrip().endswith(_SENTENCE_END):
            continue
        at = _between(tokens[i], tokens[i + 1])
        # The previous decode must agree: a period at the edge of the window is often a guess.
        if seconds - at >= _MIN_REST_SEC and self._last_partial.startswith(_joined(tokens[:i + 1])):
            return i + 1, at
    # Sentence ended, then a long silence in two decodes: keep it all and drop the silence,
    # so a pause before the key release leaves little to decode.
    if (seconds - _spoken_until(tokens) >= _STABLE_TAIL_SEC and tokens[-1][0].rstrip().endswith(_SENTENCE_END)
            and self._last_partial == _joined(tokens)):
        return len(tokens), seconds - _MIN_REST_SEC
    return None
