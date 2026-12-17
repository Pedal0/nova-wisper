def announce_ready(self) -> None:
    if self.transcriber.backend != self.transcriber.config.backend:
        self.overlay.flash("Repli Parakeet actif", duration_ms=4000)
    else:
        self.overlay.flash("Nova prête", duration_ms=1200)
