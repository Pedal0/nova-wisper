def _close_file(self) -> None:
    if self.wav:
        self.wav.close()
        self.file.close()
        self.chunk["closed"] = True
        self.wav = self.file = None
        self.chunk = None
        self.save()
