def resources(self, acquire: bool) -> None:
    with self.resource_lock:
        if acquire and self.quitting:
            raise InterruptedError("Nova se ferme")
        self.meeting_active = acquire
        if acquire:
            self.transcriber.unload()
            self.orch.cancel()
        elif self.listening and not self.paused and not self.quitting:
            self.transcriber.resume()
            self.transcriber.preload()
