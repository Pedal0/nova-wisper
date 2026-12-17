from __future__ import annotations

from wisper.shared.windows_startup.startup_enabled import startup_enabled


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
