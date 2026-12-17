def toggle_recording(self):
    self.schedule(self._stop_recording if self.recording else self._preflight)
