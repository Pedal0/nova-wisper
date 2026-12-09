"""Native HUD regressions: late frames, interruptions and growing ASR previews."""
import math
import ctypes
from types import SimpleNamespace

import pytest

from wisper.overlay import overlay as ui


@pytest.fixture
def hud(monkeypatch):
    monkeypatch.setattr(ui, "_reduced_motion", lambda: False)
    value = ui.OverlayHUD(width=220)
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
    monkeypatch.setattr(ui, "time", SimpleNamespace(perf_counter=lambda: now[0]))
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
        rect = ctypes.cast(pointer, ctypes.POINTER(ui.wintypes.RECT)).contents
        rect.left, rect.top, rect.right, rect.bottom = 100, 200, 1500, 900
        return 1
    monkeypatch.setattr(ui.ctypes.windll, "user32", SimpleNamespace(SystemParametersInfoW=work_area))
    assert ui._screen_bottom_center(400, 120) == (600, 740)


def test_reduced_motion_skips_stage_delays_but_keeps_confirmation(hud, monkeypatch):
    monkeypatch.setattr(ui, "_reduced_motion", lambda: True)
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
    monkeypatch.setattr(ui, "_reduced_motion", lambda: True)
    show(hud)
    hud._start_type("Transcription disponible")
    assert hud._current_text == "Transcription disponible"
    assert hud._root.wm_attributes("-alpha") == 1
    assert hud._tick_after is None and not hud._timer_active
    hud._visible = False
    hud._ensure_animation()
    assert hud._root.state() == "withdrawn"


def test_timer_precision_is_balanced_on_window_destruction(hud, monkeypatch):
    calls = []
    monkeypatch.setattr(ui.ctypes.windll, "winmm", SimpleNamespace(
        timeBeginPeriod=lambda period: calls.append(("begin", period)) or 0,
        timeEndPeriod=lambda period: calls.append(("end", period)) or 0))
    show(hud)
    hud._ensure_animation()
    hud._root.destroy()
    assert calls == [("begin", 1), ("end", 1)]
    assert hud._root is None and hud._tick_after is None
