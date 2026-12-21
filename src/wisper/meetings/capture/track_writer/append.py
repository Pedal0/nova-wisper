from wisper.meetings.capture.constants import RATE


def append(self, pcm: bytes, start: float) -> None:
    if len(pcm) % (self.channels * 2):
        raise ValueError("Trame PCM incomplète")
    if self.end is not None and abs(start - self.end) > .25:
        self.close()  # Preserve clock discontinuities as separate time ranges.
    if self.rate != RATE or self.channels != 1:
        start -= self.held  # The output starts with what the resampler held back.
        pcm = self._mono16k(pcm)
    self._write(pcm, start)
