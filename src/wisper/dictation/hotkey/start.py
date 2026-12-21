from __future__ import annotations

import logging

import keyboard

logger = logging.getLogger(__name__)


def start(self) -> None:
    self._unhook = keyboard.hook(self._handle_blocking, suppress=True)
    self._suppressed = True
    logger.info(
        "HotkeyListener active on '%s' (key suppressed from OS)", self._hotkey
    )
