import time

import pytest

pytest.importorskip("ctypes.wintypes")
from wisper.ui.tk.overlay.overlay_hud.overlay_hud import OverlayHUD


def pump(overlay, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        overlay._root.update()
        time.sleep(0.01)


def test_new_flash_or_dictation_cancels_previous_auto_hide():
    overlay = OverlayHUD()
    try:
        overlay.create_window()
    except Exception as exc:  # no desktop session
        pytest.skip(f"Tk unavailable: {exc}")
    try:
        overlay.flash("Chargement du modèle…", duration_ms=300)
        pump(overlay, 0.05)
        overlay.show()  # a dictation starts before the flash expires
        pump(overlay, 0.5)
        assert overlay._visible  # the stale flash timer must not hide it
        overlay.flash("Nova prête", duration_ms=100)
        pump(overlay, 0.3)
        assert not overlay._visible  # a flash alone still auto-hides
    finally:
        overlay._root.destroy()
