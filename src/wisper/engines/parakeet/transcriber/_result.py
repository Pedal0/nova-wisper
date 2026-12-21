import numpy as np


def _result(self, samples: np.ndarray, sample_rate: int):
    if self._recognizer is None:
        return None
    if samples.ndim > 1:
        samples = samples.reshape(-1)
    samples = np.ascontiguousarray(samples, dtype=np.float32)
    # Model requires at least ~0.5s of audio, otherwise shape {0,128} → RuntimeError
    if samples.size < sample_rate // 2:
        return None
    stream = self._recognizer.create_stream()
    stream.accept_waveform(sample_rate, samples)
    self._recognizer.decode_stream(stream)
    return stream.result
