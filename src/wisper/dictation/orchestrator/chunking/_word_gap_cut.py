from __future__ import annotations

from wisper.dictation.orchestrator.constants import _CLAUSE_END, _MIN_REST_SEC, _STABLE_TAIL_SEC
from wisper.dictation.orchestrator.tokens._between import _between
from wisper.dictation.orchestrator.tokens._joined import _joined
from wisper.dictation.orchestrator.tokens._spoken_until import _spoken_until


def _word_gap_cut(self, tokens, seconds: float) -> tuple[int, float] | None:
    """No sentence end for too long: cut in the widest silence, after a comma if possible."""
    best = None  # (score, tokens to commit, cut time)
    silence = seconds - _spoken_until(tokens)
    if silence >= _STABLE_TAIL_SEC and self._last_partial == _joined(tokens):
        best = (silence + 1, len(tokens), seconds - _MIN_REST_SEC)  # after the last word: keep it all
    if best is None or tokens[0][1] > best[0]:
        best = (tokens[0][1], 0, max(0.0, tokens[0][1] - .5))  # before the first word: drop the silence only
    for i, nxt in enumerate(tokens[1:]):
        if nxt[1] > seconds - _STABLE_TAIL_SEC:
            break
        if not nxt[0].startswith(" "):
            continue  # inside a word
        end = tokens[i][1] + tokens[i][2]
        score = nxt[1] - end + (.5 if tokens[i][0].rstrip().endswith(_CLAUSE_END) else 0)
        if score >= best[0]:
            best = (score, i + 1, _between(tokens[i], nxt))
    return best[1:]
