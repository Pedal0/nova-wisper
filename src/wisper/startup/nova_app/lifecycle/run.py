import logging
import os
import threading

logger = logging.getLogger(__name__)


def run(self) -> int:
    if not self._build_ui():
        return 1
    self._build_features()
    self._build_windows()

    threading.Thread(target=self._start_background, daemon=True).start()
    if not self.ui:
        self.overlay.start()
    else:
        self.ui.wait()  # returns on Quitter, or if the UI process dies
        if not self.quitting:
            logger.warning("nova-ui ended unexpectedly; shutting Nova down")
            self.on_quit()  # same path as Quitter: pending meeting edits are saved, the engine stops
        self.shutdown_done.wait(30)
    self.hotkey.stop()
    self.transcriber.unload()
    self.instance.close()
    if self.tk_host:
        self.tk_host.close()
        self.tk_host.join(5)
        logging.shutdown()
        # Tkinter widgets still referenced here would be freed by this thread, which makes Tcl panic.
        os._exit(0)
    return 0
