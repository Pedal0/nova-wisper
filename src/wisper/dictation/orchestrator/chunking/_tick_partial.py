from __future__ import annotations

import time


def _tick_partial(self) -> None:
    """One partial pass: either close a chunk, or refresh the preview.

    Chunks bounded by sentence ends (engines with word times) or by
    silence (without), force-split when too long, are transcribed
    once, buffered, and their audio dropped — decodes stay
    short no matter how long the dictation runs.  Nothing is typed until
    the key is released; the overlay is the live preview.
    """
    seg = self.audio.snapshot(self._offset)
    if seg.size == 0:
        return

    if self.realtime_typing and self.live_preview and self._timed:
        if time.monotonic() < self._next_preview:
            return
        handled = self._tick_sentences(seg)
        if handled:
            return
        # None: no word times (Cohere without torchaudio), for good.  False: empty decode, which Parakeet int8
        # sometimes returns for real speech: this once, split at pauses below, decoding the chunk alone.
        self._timed = handled is not None

    if self.realtime_typing:
        limit = int(self.sample_rate * self.max_chunk_sec)
        split = self._completed_phrase(seg[:limit])
        if split:
            self._commit_chunk(seg, split)
            return

        # No pause for too long: force a split at the quietest point —
        # long windows lag AND make the multilingual model drift to the
        # wrong language.
        if seg.size > limit:
            self._commit_chunk(seg, self._quietest_split(seg[:limit]))
            return

    if not self.live_preview or time.monotonic() < self._next_preview:
        return
    text = self._decode(seg)
    self._preview_audio = seg
    self._next_preview = time.monotonic() + self.partial_interval_sec
    if text != self._last_partial:
        self._last_partial = text
        self._preview(text)
