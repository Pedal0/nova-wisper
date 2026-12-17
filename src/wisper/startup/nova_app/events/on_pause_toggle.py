def on_pause_toggle(self, want_paused: bool) -> None:
    with self.resource_lock:
        self.paused = want_paused
        if self.paused:
            self.transcriber.unload()
            self.orch.cancel()
        elif self.listening and not self.meeting_active and not self.quitting:
            self.transcriber.resume()
            self.transcriber.preload()
        self.overlay.flash("Nova en pause" if self.paused else "Nova prête", duration_ms=1500)
