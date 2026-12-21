def close(self) -> None:
    """End the time range, at a clock gap or at the stop."""
    try:
        if self.resampler and self.end is not None:
            # The resampler holds back about 1 ms: it belongs before the gap.
            self._write(b"".join(f.to_ndarray().tobytes() for f in self.resampler.resample(None)), self.end)
    finally:
        self.resampler = self.end = None
        self.held = 0.0
        self._close_file()
