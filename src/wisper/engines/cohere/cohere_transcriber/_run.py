from __future__ import annotations

import logging

import numpy as np

from wisper.engines.cohere._words import _words

logger = logging.getLogger(__name__)


def _run(self, samples: np.ndarray, sample_rate: int, timed: bool):
    with self._lock:
        if not self.loaded or samples.size < sample_rate // 2:
            return [] if timed else ""
        if sample_rate != 16000:
            raise ValueError("Cohere expects 16000 Hz mono audio; resample before transcription.")
        if samples.ndim != 1 or not np.isfinite(samples).all():
            raise ValueError("Audio must be a finite mono waveform.")
        if not np.any(samples):
            return [] if timed else ""
        import torch
        with torch.inference_mode():
            inputs = self._processor.apply_transcription_request(
                np.ascontiguousarray(samples, dtype=np.float32),
                language=self._language, transcript_mode=self._mode,
            ).to(self._model.device, dtype=self._model.dtype)
            if not timed:
                outputs = self._model.generate(**inputs)
                return self._processor.decode(
                    outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"],
                )[0].strip()
            # Word times come from the same encoder pass (needs torchaudio for the CTC alignment).
            try:
                outputs = self._model.generate(**inputs, return_alignment_logits=True)
                aligned = self._processor.align_word_timestamps(
                    self._processor.decode(outputs.sequences, skip_special_tokens=True), outputs.alignment_logits,
                    inputs["attention_mask"], language=self._language, audio_chunk_index=inputs["audio_chunk_index"],
                )[0]
            except Exception:
                # A failed alignment (or a variant without it) must not cancel the work: callers fall back.
                logger.exception("Cohere word alignment failed; falling back to plain text")
                self._word_times = False  # one failure, not a double decode and a traceback per segment
                return None
        return _words(aligned["text"], aligned["chunks"])
