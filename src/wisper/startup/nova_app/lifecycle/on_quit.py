import logging
import threading

logger = logging.getLogger(__name__)


def on_quit(self) -> None:
    def begin():
        if self.quitting:
            return
        self.meetings_manager.save_pending()
        self.settings.close()
        self.quitting = True
        def finish():
            try:
                self.hotkey.stop()
                self.transcriber.unload()
                with self.resource_lock:
                    # A concurrent model switch may have been starting as quit interrupted it.
                    self.transcriber.unload()
                    self.orch.cancel()
                self.meetings_manager.close()
                self.tray.stop()
                self.overlay.close()
                self.shutdown_done.set()
            except Exception as exc:
                logger.exception("Could not finalize Nova shutdown")
                def failed(error=exc):
                    self.quitting = False
                    text = f"Finalisation impossible : {error}. Réessayer Quitter après avoir vérifié le disque."
                    if self.ui:
                        self.overlay.flash(text, duration_ms=8000)
                        return
                    from tkinter import messagebox
                    messagebox.showerror("Fermeture de Nova", text, parent=self.tk_root)
                self.schedule_tk(failed)
        threading.Thread(target=finish, daemon=False).start()
    self.schedule_tk(begin)
