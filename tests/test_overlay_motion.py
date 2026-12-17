"""Native HUD regressions: late frames, interruptions and growing ASR previews."""
import importlib
import math
import ctypes
import pkgutil
import time
from ctypes import wintypes
from types import SimpleNamespace

import pytest

import wisper.ui.tk.overlay as overlay
from wisper.ui.tk.overlay._pill_layers import _pill_layers
from wisper.ui.tk.overlay._reduced_motion import _reduced_motion
from wisper.ui.tk.overlay._screen_bottom_center import _screen_bottom_center
from wisper.ui.tk.overlay.constants import _AMBIENT_FRAMES
from wisper.ui.tk.overlay.overlay_hud.overlay_hud import OverlayHUD


READERS = {}  # name -> overlay modules reading it, found once while nothing is patched


def patch_readers(monkeypatch, name, original, value):
    """Patches `name` in every overlay module that reads it (the one that defines it excepted)."""
    if name not in READERS:
        modules = [importlib.import_module(info.name)
                   for info in pkgutil.walk_packages(overlay.__path__, overlay.__name__ + ".")]
        READERS[name] = [m for m in modules if getattr(m, name, None) is original
                         and m.__name__ != getattr(original, "__module__", None)]
    assert READERS[name], f"no overlay module reads {name}"
    for module in READERS[name]:
        monkeypatch.setattr(module, name, value)


def reduced_motion(monkeypatch, value):
    patch_readers(monkeypatch, "_reduced_motion", _reduced_motion, lambda: value)


@pytest.fixture
def hud(monkeypatch):
    reduced_motion(monkeypatch, False)
    value = OverlayHUD(width=220)
    try:
        value.create_window()
    except Exception as exc:
        pytest.skip(f"Tk unavailable: {exc}")
    yield value
    if value._root:
        value._root.destroy()


@pytest.fixture
def clock(monkeypatch, hud):
    now = [100.0]
    patch_readers(monkeypatch, "time", time, SimpleNamespace(perf_counter=lambda: now[0]))
    def advance(seconds):
        now[0] += seconds
        if hud._tick_after:
            hud._root.after_cancel(hud._tick_after)
        hud._tick()
    return advance


def show(hud):
    hud._visible = True
    hud._on_show()


def test_delayed_frames_catch_up_and_reversals_preserve_opacity(hud, clock):
    show(hud)
    clock(.14)
    alpha = hud._root.wm_attributes("-alpha")
    assert 0 < alpha < 1
    hud._visible = False
    clock(0)
    assert hud._root.wm_attributes("-alpha") == alpha
    clock(.04)
    alpha = hud._root.wm_attributes("-alpha")
    show(hud)
    clock(0)
    assert hud._root.wm_attributes("-alpha") == alpha
    clock(.3)  # one late frame must finish, not stretch the entrance
    assert hud._root.wm_attributes("-alpha") == 1
    hud._visible = False
    clock(.2)
    assert hud._root.state() == "withdrawn"
    assert hud._tick_after is None and not hud._timer_active


def test_preview_catches_up_quickly_and_latest_correction_wins(hud, clock):
    show(hud)
    clock(.3)
    original = "Bonjour, je souhaite envoyer le document demain matin. " * 30
    hud._start_type(original)
    clock(.06)
    assert 0 < len(hud._current_text) < len(original)
    latest = "Bonjour, je souhaite envoyer le document vendredi matin. " * 30
    hud._start_type(latest)
    clock(.2)
    assert hud._current_text == latest
    assert hud._canvas.itemcget(hud._text_id, "text") == hud._visible_text(latest)
    hud._start_type("Bonjour")  # a shorter ASR correction cancels the long reveal
    clock(.2)
    assert hud._current_text == "Bonjour"
    assert hud._canvas.itemcget(hud._text_id, "text") == "Bonjour"


def test_hidden_preview_cannot_reappear_in_the_next_dictation(hud, clock):
    show(hud)
    hud._start_type("Ancien texte encore en cours d’affichage")
    clock(.04)
    hud._visible = False
    clock(.2)
    hud._start_type("Une mise à jour arrivée trop tard")
    show(hud)
    clock(.3)
    assert hud._current_text == ""
    assert hud._canvas.itemcget(hud._text_id, "text") == "Je vous écoute…"


def test_long_preview_clipping_has_bounded_font_measurements(hud, monkeypatch):
    text = "La réunion confirme la livraison du projet vendredi. " * 100
    measure = hud._font.measure
    calls = []
    def counted(value):
        calls.append(len(value))
        return measure(value)
    monkeypatch.setattr(hud._font, "measure", counted)
    clipped = hud._visible_text(text)
    assert len(calls) <= math.ceil(math.log2(len(text))) + 2
    assert clipped.startswith("…") and text.endswith(clipped[1:])
    assert measure(clipped) <= hud._text_max_w
    assert measure("…" + text[-len(clipped):]) > hud._text_max_w


def test_steady_wave_only_moves_with_the_float_not_opacity(hud, clock, monkeypatch):
    show(hud)
    clock(.3)
    def unnecessary(*args, **kwargs):
        pytest.fail("Stable HUD must not reset opacity")
    monkeypatch.setattr(hud._root, "wm_attributes", unnecessary)
    before = hud._canvas.coords(hud._bars[0])
    original_y = hud._root.winfo_y()
    clock(.04)
    assert hud._canvas.coords(hud._bars[0]) != before
    assert abs(hud._root.winfo_y() - original_y) <= 4


def test_stage_sequence_is_visible_even_if_injection_finishes_before_next_frame(hud):
    import time

    def pump(seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            hud._root.update()
            time.sleep(.01)

    hud.show()
    pump(.32)
    assert hud._canvas.itemcget(hud._text_id, "text") == "Je vous écoute…"
    hud.update("Bonjour provisoire")
    pump(.22)
    assert hud._mode == "preview"
    assert hud._canvas.itemcget(hud._text_id, "text") == "Bonjour provisoire"
    hud.processing()
    hud.final("Bonjour final.")
    hud.inserting()
    hud.inserted()
    pump(.05)
    assert hud._mode == "processing"
    assert hud._canvas.itemcget(hud._text_id, "text")
    pump(.24)
    assert hud._mode == "final"
    pump(.41)
    assert hud._mode == "inserting"
    pump(.30)
    assert hud._mode == "inserted"
    assert hud._canvas.itemcget(hud._text_id, "text") == "Bonjour final."
    pump(1.15)
    assert not hud._visible


def test_new_dictation_cancels_old_completion_and_old_updates(hud):
    hud.show()
    hud._root.update()
    hud.processing()
    hud.final("Ancien texte")
    hud.inserting()
    hud.inserted()
    hud._root.update()
    hud.hide()
    hud.show()
    hud.update("Nouvelle phrase")
    hud._root.update()
    assert hud._mode == "preview"
    assert hud._canvas.itemcget(hud._text_id, "text") != "Ancien texte"
    hud._root.after(0, hud._root.quit)
    hud._root.mainloop()
    assert hud._stage_after is None


def test_primary_work_area_position_is_bottom_center_above_taskbar(monkeypatch):
    def work_area(action, _arg, pointer, _flags):
        assert action == 0x30
        rect = ctypes.cast(pointer, ctypes.POINTER(wintypes.RECT)).contents
        rect.left, rect.top, rect.right, rect.bottom = 100, 200, 1500, 900
        return 1
    monkeypatch.setattr(ctypes.windll, "user32", SimpleNamespace(SystemParametersInfoW=work_area))
    assert _screen_bottom_center(400, 120) == (600, 740)


def test_compact_hud_keeps_text_and_wave_without_dashboard_chrome(hud):
    assert (hud._width, hud._height) == (380, 90)
    assert len(hud._canvas.find_all()) == 8  # surface, five bars, state, transcript
    hud.show()
    hud._root.update()
    hud.update("Des mots provisoires")
    hud._root.update()
    assert hud._canvas.itemcget(hud._status_id, "text") == "Aperçu provisoire"


def test_spectral_halo_lives_outside_dark_opaque_glass():
    body, halo = _pill_layers(380, 90, 356, 66)
    assert body.getpixel((8, 45))[3] == 0  # Tk must show the chroma key, not dark premultiplied pixels.
    assert body.getpixel((371, 45))[3] == 0
    assert body.getpixel((190, 45))[3] == 255 and max(body.getpixel((190, 45))[:3]) < 55
    assert 0 < halo.getpixel((8, 45))[3] < 255 and halo.getpixel((8, 45))[2] > halo.getpixel((8, 45))[0]
    assert 0 < halo.getpixel((371, 45))[3] < 255 and halo.getpixel((371, 45))[0] > halo.getpixel((371, 45))[2]
    assert body.getpixel((12, 45))[1] > body.getpixel((12, 45))[0] * 2  # Saturated rim, not gray.


def test_rim_and_halo_colors_travel_around_the_pill():
    first, glow = _pill_layers(380, 90, 356, 66)
    moved, moved_glow = _pill_layers(380, 90, 356, 66, phase=.25)
    assert first.getpixel((190, 12)) != moved.getpixel((190, 12))
    assert first.getpixel((190, 77)) != moved.getpixel((190, 77))
    assert glow.getpixel((190, 5)) != moved_glow.getpixel((190, 5))
    assert first.getpixel((190, 12)) == _pill_layers(380, 90, 356, 66, phase=1)[0].getpixel((190, 12))


def test_halo_is_behind_tk_click_through_and_closes_with_it(hud, clock):
    from ctypes import wintypes

    user = ctypes.WinDLL("user32")
    user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user.GetAncestor.restype = wintypes.HWND
    user.WindowFromPoint.argtypes = [wintypes.POINT]
    user.WindowFromPoint.restype = wintypes.HWND
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    user.IsWindowVisible.restype = wintypes.BOOL
    user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    halo = hud._halo._hwnd
    show(hud)
    clock(.3)
    hud._root.update()
    tk_root = user.GetAncestor(hud._root.winfo_id(), 2)
    assert user.IsWindowVisible(halo)
    windows = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        windows.append(hwnd)
        return True
    user.EnumWindows(visit, 0)
    assert windows.index(tk_root) < windows.index(halo)  # Front to back.
    pill_rect, halo_rect = wintypes.RECT(), wintypes.RECT()
    user.GetWindowRect(tk_root, ctypes.byref(pill_rect))
    user.GetWindowRect(halo, ctypes.byref(halo_rect))
    assert (pill_rect.left, pill_rect.top, pill_rect.right, pill_rect.bottom) == (
        halo_rect.left, halo_rect.top, halo_rect.right, halo_rect.bottom)
    outside = user.WindowFromPoint(wintypes.POINT(hud._base_x + 7, hud._base_y + 45))
    assert user.GetAncestor(outside, 2) != halo
    hud._visible = False
    clock(.2)
    assert not user.IsWindowVisible(halo)
    hud._root.destroy()
    assert not user.IsWindow(halo)


def test_halo_moves_by_precomputed_frames_without_rerendering(hud, clock):
    show(hud)
    clock(.3)
    first = hud._canvas.itemcget(hud._pill_img_id, "image")
    clock(.3)
    assert hud._canvas.itemcget(hud._pill_img_id, "image") != first
    assert len(hud._ambient_frames) == _AMBIENT_FRAMES


def test_unavailable_halo_keeps_tk_capsule_without_glow_buffers(monkeypatch):
    def unavailable(*args):
        raise OSError("Layered windows unavailable")
    monkeypatch.setattr("wisper.ui.tk.overlay.overlay_hud.build.create_window.HaloWindow", unavailable)
    reduced_motion(monkeypatch, True)
    value = OverlayHUD()
    try:
        value.create_window()
    except Exception as exc:
        pytest.skip(f"Tk unavailable: {exc}")
    try:
        value.show()
        value._root.update()
        assert value._halo is None and not value._morph_glows and not value._ambient_glows
        assert value._root.wm_attributes("-alpha") == 1
        assert value._canvas.itemcget(value._status_id, "text") == "Écoute"
    finally:
        value._root.destroy()


def test_failed_halo_update_releases_unused_glow_buffers(hud, monkeypatch):
    def fail(*args):
        raise OSError("Layered window update failed")
    monkeypatch.setattr(hud._halo, "update", fail)
    show(hud)
    assert hud._halo is None and not hud._morph_glows and not hud._ambient_glows
    assert hud._root.state() == "normal"


def test_reduced_motion_skips_stage_delays_but_keeps_confirmation(hud, monkeypatch):
    reduced_motion(monkeypatch, True)
    hud.show()
    hud._root.update()
    hud.processing()
    hud.final("Texte final.")
    hud.inserting()
    hud.inserted()
    hud._root.update()
    assert hud._mode == "inserted"
    assert hud._canvas.itemcget(hud._text_id, "text") == "Texte final."
    assert hud._tick_after is None


def test_reduced_motion_shows_text_immediately_without_animation_timers(hud, monkeypatch):
    reduced_motion(monkeypatch, True)
    show(hud)
    hud._start_type("Transcription disponible")
    assert hud._current_text == "Transcription disponible"
    assert hud._root.wm_attributes("-alpha") == 1
    assert ctypes.windll.user32.IsWindowVisible(hud._halo._hwnd)
    assert hud._tick_after is None and not hud._timer_active
    hud._visible = False
    hud._ensure_animation()
    assert hud._root.state() == "withdrawn"
    assert not ctypes.windll.user32.IsWindowVisible(hud._halo._hwnd)


def test_timer_precision_is_balanced_on_window_destruction(hud, monkeypatch):
    calls = []
    monkeypatch.setattr(ctypes.windll, "winmm", SimpleNamespace(
        timeBeginPeriod=lambda period: calls.append(("begin", period)) or 0,
        timeEndPeriod=lambda period: calls.append(("end", period)) or 0))
    show(hud)
    hud._ensure_animation()
    hud._root.destroy()
    assert calls == [("begin", 1), ("end", 1)]
    assert hud._root is None and hud._tick_after is None
