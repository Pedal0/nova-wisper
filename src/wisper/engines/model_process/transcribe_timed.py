def transcribe_timed(self, samples, sample_rate=16000):
    """(token, start, duration) list, or None when the engine has no timestamps."""
    return self._request("transcribe_timed", samples, sample_rate)
