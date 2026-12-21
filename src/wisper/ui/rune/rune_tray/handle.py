from __future__ import annotations

from wisper.shared.windows_startup.set_startup import set_startup
from wisper.shared.windows_startup.startup_enabled import startup_enabled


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
