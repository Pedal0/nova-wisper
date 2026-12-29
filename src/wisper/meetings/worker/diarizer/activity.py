from __future__ import annotations

import numpy as np

from wisper.meetings.worker.diarizer.constants import FRAME, LOOKAHEAD


def activity(self, source: str, samples: np.ndarray) -> np.ndarray:
    """Probability that each of the 8 voices speaks, per 10 ms frame, for the next samples of a track.

    samples end with LOOKAHEAD steps of what follows: heard as context, not returned, and passed again next time.
    """
    import torch
    # One chunk both opens and closes the features: the processor then keeps whole frames, whatever its length.
    inputs = self._processor(samples, sampling_rate=16000, is_streaming=True, is_last_audio_chunk=True, return_tensors="pt")
    with torch.inference_mode():
        result = self._model(**inputs, speaker_cache=self._memory.get(source), num_lookahead_frames=LOOKAHEAD)
    self._memory[source] = result.speaker_cache
    return result.logits[0].sigmoid().numpy()[:samples.size // FRAME - LOOKAHEAD * 8]
