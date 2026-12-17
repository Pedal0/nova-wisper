from __future__ import annotations

import keyboard


def stop(self) -> None:
    if self._unhook is not None:
        keyboard.unhook(self._unhook)
        self._unhook = None
