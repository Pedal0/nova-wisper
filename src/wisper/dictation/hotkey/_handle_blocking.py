from __future__ import annotations

import keyboard


def _handle_blocking(self, event: keyboard.KeyboardEvent) -> bool:
    """Return True to let the key through, False to swallow it."""
    if (event.name or "").lower() not in self._names:
        return True
    if event.event_type == keyboard.KEY_DOWN:
        if not self._held:  # ignore key auto-repeat
            self._held = True
            self._dispatch(self._on_press)
    elif self._held:
        self._held = False
        self._dispatch(self._on_release)
    return False  # the OS never sees the PTT key
