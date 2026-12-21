def guarded_release(self) -> None:
    try:
        self.orch.on_release()
        if self.transcriber.backend != self.transcriber.config.backend:
            self.overlay.flash("Repli Parakeet actif", duration_ms=4000)
    except Exception:
        if not self.meeting_active and not self.paused and not self.quitting:
            self.overlay.flash("Dictée indisponible · vérifier Paramètres", duration_ms=5000)
        raise
