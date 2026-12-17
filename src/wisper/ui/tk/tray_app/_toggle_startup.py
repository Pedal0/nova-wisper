from __future__ import annotations

from wisper.shared.windows_startup.set_startup import set_startup
from wisper.shared.windows_startup.startup_enabled import startup_enabled


def _toggle_startup(self) -> None:
    set_startup(None if startup_enabled() else self._startup_cmd)
    self._icon.update_menu()
