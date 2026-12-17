"""The tray menu in the Rune UI: same constructor as TrayApp, state pushed to nova-ui as `tray` messages."""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from wisper.shared.windows_startup.set_startup import set_startup
from wisper.shared.windows_startup.startup_enabled import startup_enabled

logger = logging.getLogger(__name__)


class RuneTray:
    def __init__(
        self,
        on_toggle: Callable[[bool], None],
        on_quit: Callable[[], None],
        on_notes: Callable[[], None] | None = None,
        on_launcher: Callable[[], None] | None = None,
        startup_cmd: str | None = None,
        on_pause_toggle: Callable[[bool], None] | None = None,
        models: list[tuple[str, str]] | None = None,
        current_model: Callable[[], str] | None = None,
        model_available: Callable[[str], bool] | None = None,
        on_model: Callable[[str], None] | None = None,
        on_settings: Callable[[], None] | None = None,
        on_meetings: Callable[[], None] | None = None,
        on_record: Callable[[], None] | None = None,
        is_recording: Callable[[], bool] = lambda: False,
        is_meeting_busy: Callable[[], bool] = lambda: False,
        *,
        ui,
    ) -> None:
        self._ui = ui
        self._on_toggle, self._on_quit = on_toggle, on_quit
        self._on_notes, self._on_launcher = on_notes, on_launcher
        self._startup_cmd = startup_cmd
        self._on_pause_toggle, self._on_model = on_pause_toggle, on_model
        self._on_settings, self._on_meetings, self._on_record = on_settings, on_meetings, on_record
        self._is_recording, self._is_meeting_busy = is_recording, is_meeting_busy
        self._models = models or []
        self._current_model = current_model or (lambda: "")
        self._model_available = model_available or (lambda key: True)
        self._listening = True
        self._paused = False
        self._busy: str | None = None  # "pausing" | "resuming" | "loading": blocks another pause or switch
        self._lock = threading.Lock()
        self.idle = threading.Event()
        self.idle.set()

    def push(self) -> None:
        self._ui.send(
            "tray",
            listening=self._listening,
            paused=self._paused,
            busy=self._busy,
            model=self._current_model(),
            models=[{"key": k, "label": label, "available": self._model_available(k)} for k, label in self._models],
            startup=startup_enabled() if self._startup_cmd else None,
            recording=self._is_recording(),
            meeting_busy=self._is_meeting_busy(),
        )

    def run_detached(self) -> None:
        self.push()

    def refresh(self) -> None:
        """Meetings changed (recording started or stopped): redraw the menu."""
        self.push()

    def stop(self) -> None:
        pass

    def handle(self, item_id: str) -> None:
        """One click from the native menu (called on the UI reader thread)."""
        if item_id == "listening":
            self._listening = not self._listening
            self._on_toggle(self._listening)
            self.push()
        elif item_id.startswith("model:") and self._on_model:
            key = item_id.split(":", 1)[1]
            self._run_busy("loading", lambda: self._on_model(key))
        elif item_id == "pause" and self._on_pause_toggle:
            target = not self._paused
            self._run_busy("pausing" if target else "resuming", lambda: self._on_pause_toggle(target),
                           on_success=lambda: setattr(self, "_paused", target))
        elif item_id == "settings" and self._on_settings:
            self._on_settings()
        elif item_id == "record" and self._on_record:
            self._on_record()
        elif item_id == "meetings" and self._on_meetings:
            self._on_meetings()
        elif item_id == "notes" and self._on_notes:
            self._on_notes()
        elif item_id == "apps" and self._on_launcher:
            self._on_launcher()
        elif item_id == "startup" and self._startup_cmd:
            set_startup(None if startup_enabled() else self._startup_cmd)
            self.push()
        elif item_id == "quit":
            self._on_quit()

    def _run_busy(self, busy: str, action: Callable[[], None], on_success: Callable[[], None] | None = None) -> bool:
        """Runs a slow action on a thread; False (and nothing runs) while another one is in progress."""
        with self._lock:
            if self._busy:
                return False
            self._busy = busy
            self.idle.clear()
        self.push()

        def run() -> None:
            try:
                action()
                if on_success:
                    on_success()
            except Exception:
                logger.exception("tray action %s failed", busy)
            finally:
                with self._lock:
                    self._busy = None
                self.push()
                self.idle.set()

        threading.Thread(target=run, daemon=True).start()
        return True
