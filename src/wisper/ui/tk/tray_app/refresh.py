from __future__ import annotations

from wisper.ui.tk.tray_app._make_icon import _make_icon


def refresh(self) -> None:
    recording = self._is_recording()
    self._icon.icon = _make_icon(recording)
    self._icon.title = "Nova — enregistrement en cours" if recording else "Nova voice dictation"
    self._icon.update_menu()
