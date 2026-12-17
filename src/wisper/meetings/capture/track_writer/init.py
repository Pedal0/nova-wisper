from pathlib import Path


def __init__(self, folder: Path, track: dict, save, seconds: float = 10):
    self.folder, self.track, self.save = folder, track, save
    self.limit = int(seconds * track["rate"])
    self.wav = self.file = None
    self.chunk = None
