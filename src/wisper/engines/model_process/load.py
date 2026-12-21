def load(self):
    """Start the engine now (explicit model switch) rather than on first dictation."""
    self.resume()
    self._load()
