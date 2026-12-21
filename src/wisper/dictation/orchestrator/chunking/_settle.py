from __future__ import annotations

from wisper.dictation.orchestrator.constants import _MIN_REST_SEC, _SENTENCE_END
from wisper.dictation.orchestrator.tokens._between import _between
from wisper.dictation.orchestrator.tokens._joined import _joined


def _settle(self) -> None:
    """At release, keep the words the last preview was sure of: only its end and what followed is decoded.

    The last sentences are not committed yet when the key goes up right after speaking; decoding them
    all again would make a slow engine (Cohere on CPU) keep the user waiting.
    """
    if not self._heard:
        return
    tokens, seconds = self._heard
    for i in range(len(tokens) - 1, 0, -1):
        if tokens[i][0].startswith(" ") and tokens[i][1] <= seconds - _MIN_REST_SEC:
            head, rest = _joined(tokens[:i]), _joined(tokens[i:])
            self._commit(head, int(_between(tokens[i - 1], tokens[i]) * self.sample_rate))
            self._lowercase_next = not head.endswith(_SENTENCE_END) and rest[:1].islower()
            self._last_partial = rest
            return
