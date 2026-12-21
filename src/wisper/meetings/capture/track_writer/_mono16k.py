import numpy as np

from wisper.meetings.capture.constants import RATE


def _mono16k(self, pcm: bytes) -> bytes:
    samples = np.frombuffer(pcm, dtype="<i2").reshape(-1, self.channels)
    mono = np.rint(samples.mean(axis=1)).astype("<i2")  # The same average as read_audio.
    if self.rate == RATE:
        return mono.tobytes()
    import av
    if self.resampler is None:
        self.resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
    frame = av.AudioFrame.from_ndarray(mono.reshape(1, -1), format="s16", layout="mono")
    frame.sample_rate = self.rate
    # The filter state carries from block to block: no click at block or file edges.
    out = b"".join(f.to_ndarray().tobytes() for f in self.resampler.resample(frame))
    self.held += mono.size / self.rate - len(out) / 2 / RATE
    return out
