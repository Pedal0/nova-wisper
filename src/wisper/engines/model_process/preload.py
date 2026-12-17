import logging
import threading


def preload(self):
    """Warm the engine without blocking the UI or reopening a paused process."""
    def prepare():
        try:
            self._load()
        except InterruptedError:
            pass
        except Exception:
            logging.getLogger(__name__).exception("Dictation preloading failed")
    threading.Thread(target=prepare, daemon=True).start()
