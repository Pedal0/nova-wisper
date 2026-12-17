def transcribe(self, samples, sample_rate=16000):
    return self._request("transcribe", samples, sample_rate)
