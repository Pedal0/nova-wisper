import wave

from wisper.meetings.capture.constants import RATE


def _write(self, pcm: bytes, start: float) -> None:
    while pcm:
        if self.wav is None:
            name = f'{self.track["source"]}-{len(self.track["chunks"]):05d}.wav'
            self.chunk = {"file": name, "start": max(0, start), "frames": 0, "duration": 0, "closed": False}
            self.track["chunks"].append(self.chunk)
            self.file = (self.folder / name).open("wb")
            self.wav = wave.open(self.file, "wb")
            self.wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            self.save()
        frames = min(len(pcm) // 2, self.limit - self.chunk["frames"])
        part, pcm = pcm[:frames * 2], pcm[frames * 2:]
        self.wav.writeframes(part)
        self.file.flush()  # Header is current, including in the active chunk.
        self.chunk["frames"] += frames
        self.chunk["duration"] = self.chunk["frames"] / RATE
        self.end = self.chunk["start"] + self.chunk["duration"]
        start += frames / RATE
        if self.chunk["frames"] >= self.limit:
            self._close_file()  # Rotation only: the resampler keeps its state.
