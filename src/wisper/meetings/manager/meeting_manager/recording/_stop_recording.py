def _stop_recording(self):
    if not self.recording or self.stopping:
        return
    self.stopping = True
    self.status.set("Finalisation des pistes…")
    def done(value):
        error = self.recorder.error
        self.recorder = None
        self.stopping = False
        self._finish_activity()
        if error:
            self._error(error)
    def failed(exc):
        self.stopping = False
        self._error(exc)
    self._background(self.recorder.stop, done, failed)
