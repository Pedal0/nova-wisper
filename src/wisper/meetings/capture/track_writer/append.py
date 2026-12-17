import wave


def append(self, pcm: bytes, start: float) -> None:
    width = self.track["channels"] * 2
    if len(pcm) % width:
        raise ValueError("Trame PCM incomplète")
    if self.chunk and abs(start - (self.chunk["start"] + self.chunk["frames"] / self.track["rate"])) > .25:
        self.close()  # Preserve clock discontinuities as separate time ranges.
    while pcm:
        if self.wav is None:
            name = f'{self.track["source"]}-{len(self.track["chunks"]):05d}.wav'
            self.chunk = {"file": name, "start": max(0, start), "frames": 0, "duration": 0, "closed": False}
            self.track["chunks"].append(self.chunk)
            self.file = (self.folder / name).open("wb")
            self.wav = wave.open(self.file, "wb")
            self.wav.setparams((self.track["channels"], 2, self.track["rate"], 0, "NONE", "not compressed"))
            self.save()
        frames = min(len(pcm) // width, self.limit - self.chunk["frames"])
        part, pcm = pcm[:frames * width], pcm[frames * width:]
        self.wav.writeframes(part)
        self.file.flush()  # Header is current, including in the active chunk.
        self.chunk["frames"] += frames
        self.chunk["duration"] = self.chunk["frames"] / self.track["rate"]
        start += frames / self.track["rate"]
        if self.chunk["frames"] >= self.limit:
            self.close()
