from pathlib import Path

from wisper.meetings.capture.constants import RATE


def __init__(self, folder: Path, track: dict, save, seconds: float = 10, rate: int = RATE, channels: int = 1):
    self.folder, self.track, self.save = folder, track, save
    self.rate, self.channels = rate, channels  # Format of the PCM given to append.
    track.update(rate=RATE, channels=1)  # Stored format: what transcription reads, 32 kB/s.
    self.limit = int(seconds * RATE)
    self.wav = self.file = None
    self.chunk = None
    self.resampler = None
    self.held = 0.0  # Seconds of input the resampler holds back (about 1 ms).
    self.end = None  # Time right after the last written sample, until a gap or the stop.
