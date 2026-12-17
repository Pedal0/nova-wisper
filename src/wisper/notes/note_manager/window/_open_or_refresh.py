from __future__ import annotations



def _open_or_refresh(self) -> None:
    if self._publish:
        self._publish(self.public_items(), True)
        return
    if self._win is None or not self._win.winfo_exists():
        self._build_window()
    else:
        self._refresh_list()
        self._win.deiconify()
        self._win.lift()
        self._win.focus_force()
