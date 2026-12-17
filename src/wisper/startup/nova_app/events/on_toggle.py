import logging

logger = logging.getLogger(__name__)


def on_toggle(self, state: bool) -> None:
    with self.resource_lock:
        self.listening = state
        if not state:
            self.transcriber.unload()
            self.orch.cancel()
        elif not self.paused and not self.meeting_active and not self.quitting:
            self.transcriber.resume()
            self.transcriber.preload()
    logger.info("Listening %s", "enabled" if state else "disabled")
