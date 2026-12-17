from __future__ import annotations

import time

import numpy as np

from wisper.dictation.orchestrator.constants import _SENTENCE_END
from wisper.dictation.orchestrator.tokens._joined import _joined


def _tick_sentences(self, seg: np.ndarray) -> bool | None:
    """Preview, and commit up to the last sentence the model itself ended.

    Pauses lie: people stop mid-sentence and run sentences together.
    The model's punctuation, with its token timestamps, says where a
    sentence ended and when, so the cut lands between two words and the
    next window starts on a fresh sentence.  Returns None when the
    engine has no timestamps, False to split at pauses instead.
    """
    timed = getattr(self.transcriber, "transcribe_timed", None)
    tokens = timed(seg) if timed else None
    if tokens is None:
        return None
    self._next_preview = time.monotonic() + self.partial_interval_sec
    seconds = window = seg.size / self.sample_rate
    if tokens:
        self._heard = tokens, seconds
        self._preview_audio = seg
    elif window <= self.max_chunk_sec:
        # Parakeet int8 sometimes hears nothing in a window of real speech; a slightly longer one
        # usually works.  Never act on an empty decode.
        return True
    elif self._heard and self._heard[0]:
        tokens, seconds = self._heard  # too long already: cut within what the last decode heard
    else:
        return False  # nothing heard yet: split at the quietest point, decoding the chunk alone
    cut = self._sentence_cut(tokens, seconds)
    if cut is None and window > self.max_chunk_sec:
        cut = self._word_gap_cut(tokens, seconds)
    if cut is None:
        text = _joined(tokens)
    else:
        count, at = cut
        head, text = _joined(tokens[:count]), _joined(tokens[count:])  # text: what the next decode should agree with
        self._commit(head, int(at * self.sample_rate))
        self._heard = [(t, start - at, d) for t, start, d in tokens[count:]], seconds - at
        if head:
            # Cut inside a sentence: the next window opens with a capital that the model, seeing the context, did not write.
            self._lowercase_next = not head.endswith(_SENTENCE_END) and text[:1].islower()
    if text != self._last_partial or cut is not None:
        self._last_partial = text
        self._preview(text)
    return True
