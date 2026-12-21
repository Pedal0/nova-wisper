from __future__ import annotations

from collections.abc import Callable

import keyboard

from wisper.dictation.hotkey.constants import _ALIASES


def __init__(
    self,
    hotkey: str,
    on_press: Callable[[], None],
    on_release: Callable[[], None],
) -> None:
    self._hotkey = hotkey
    name = keyboard.normalize_name(hotkey).lower()
    self._names = _ALIASES.get(name, frozenset({name}))
    self._on_press = on_press
    self._on_release = on_release
    self._held = False
    self._unhook: Callable[[], None] | None = None
    self._suppressed = False
