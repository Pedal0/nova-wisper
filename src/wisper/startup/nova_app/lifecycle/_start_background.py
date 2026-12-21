import logging

logger = logging.getLogger(__name__)


def _start_background(self) -> None:
    self.hotkey.start()
    self.tray.run_detached()
    self.transcriber.preload()
    logger.info("Nova ready (%s). Hold '%s' to dictate.", self.transcriber.backend, self.cfg.hotkey)
    if self.transcriber.backend != self.cfg.backend:
        self.overlay.flash("Repli Parakeet actif", duration_ms=4000)
