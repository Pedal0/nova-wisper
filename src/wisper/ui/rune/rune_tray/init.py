from __future__ import annotations

import threading
from collections.abc import Callable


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
