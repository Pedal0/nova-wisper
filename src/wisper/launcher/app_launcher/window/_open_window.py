from __future__ import annotations

from wisper.launcher.constants import _DEL_FG, _SAVE_FG


def _open_window(self, status: str = "", ok: bool = True) -> None:
    if self._publish:
        self._publish(self.public_state(True, status, ok))
        return
    if self._win is None or not self._win.winfo_exists():
        self._build_window()
    else:
        self._win.deiconify()
        self._win.lift()
        self._win.focus_force()

    if status and self._status_var:
        if self._status_label:
            self._status_label.config(fg=_SAVE_FG if ok else _DEL_FG)
        self._status_var.set(status)
