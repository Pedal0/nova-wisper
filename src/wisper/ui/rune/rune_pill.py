from __future__ import annotations

from collections.abc import Callable

from wisper.ui.rune.rune_ui.rune_ui import RuneUI


class RunePill:
    """The dictation pill in the Rune UI, with the OverlayHUD methods the rest of Nova calls."""

    def __init__(self, ui: RuneUI, width: int = 380) -> None:
        self._ui = ui
        # overlay_width, at least 380 px as the tkinter pill: the phase label and the text need two lines' room.
        ui.send("pill.config", width=max(380, width))

    # The dictation's stages after the key is released (PR #9's staged pill): the UI paces them so each reads.
    def processing(self) -> None:
        self._ui.send("pill.phase", phase="processing")

    def final(self, text: str) -> None:
        self._ui.send("pill.phase", phase="final", text=text)

    def inserting(self) -> None:
        self._ui.send("pill.phase", phase="inserting")

    def inserted(self) -> None:
        self._ui.send("pill.phase", phase="inserted")

    def show(self) -> None:
        self._ui.send("pill.show")

    def hide(self) -> None:
        self._ui.send("pill.hide")

    def update(self, text: str) -> None:
        self._ui.send("pill.text", text=text)

    def flash(self, message: str, duration_ms: int = 2000) -> None:
        self._ui.send("pill.flash", text=message, ms=duration_ms)

    def schedule(self, func: Callable[[], None]) -> None:
        func()  # no UI thread to marshal onto on the Python side

    def create_window(self) -> None:
        pass

    def start(self) -> None:
        pass

    def close(self) -> None:
        self._ui.stop()
