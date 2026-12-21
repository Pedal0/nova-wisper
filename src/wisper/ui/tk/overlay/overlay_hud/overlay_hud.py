from wisper.ui.tk.overlay.overlay_hud.animation._ensure_animation import _ensure_animation
from wisper.ui.tk.overlay.overlay_hud.animation._on_destroy import _on_destroy
from wisper.ui.tk.overlay.overlay_hud.animation._start_type import _start_type
from wisper.ui.tk.overlay.overlay_hud.animation._tick import _tick
from wisper.ui.tk.overlay.overlay_hud.animation._timer_precision import _timer_precision
from wisper.ui.tk.overlay.overlay_hud.animation._update_bars import _update_bars
from wisper.ui.tk.overlay.overlay_hud.animation._update_text import _update_text
from wisper.ui.tk.overlay.overlay_hud.animation._visible_text import _visible_text
from wisper.ui.tk.overlay.overlay_hud.api.close import close
from wisper.ui.tk.overlay.overlay_hud.api.final import final
from wisper.ui.tk.overlay.overlay_hud.api.flash import flash
from wisper.ui.tk.overlay.overlay_hud.api.hide import hide
from wisper.ui.tk.overlay.overlay_hud.api.inserted import inserted
from wisper.ui.tk.overlay.overlay_hud.api.inserting import inserting
from wisper.ui.tk.overlay.overlay_hud.api.processing import processing
from wisper.ui.tk.overlay.overlay_hud.api.schedule import schedule
from wisper.ui.tk.overlay.overlay_hud.api.show import show
from wisper.ui.tk.overlay.overlay_hud.api.start import start
from wisper.ui.tk.overlay.overlay_hud.api.update import update
from wisper.ui.tk.overlay.overlay_hud.build._build_pill import _build_pill
from wisper.ui.tk.overlay.overlay_hud.build.create_window import create_window
from wisper.ui.tk.overlay.overlay_hud.build.init import __init__
from wisper.ui.tk.overlay.overlay_hud.stages._cancel_pending import _cancel_pending
from wisper.ui.tk.overlay.overlay_hud.stages._finish_insertion import _finish_insertion
from wisper.ui.tk.overlay.overlay_hud.stages._is_current import _is_current
from wisper.ui.tk.overlay.overlay_hud.stages._maybe_complete import _maybe_complete
from wisper.ui.tk.overlay.overlay_hud.stages._maybe_insert import _maybe_insert
from wisper.ui.tk.overlay.overlay_hud.stages._on_final import _on_final
from wisper.ui.tk.overlay.overlay_hud.stages._on_hide import _on_hide
from wisper.ui.tk.overlay.overlay_hud.stages._on_processing import _on_processing
from wisper.ui.tk.overlay.overlay_hud.stages._on_show import _on_show
from wisper.ui.tk.overlay.overlay_hud.stages._on_update import _on_update
from wisper.ui.tk.overlay.overlay_hud.stages._present_final import _present_final
from wisper.ui.tk.overlay.overlay_hud.stages._request_insertion import _request_insertion
from wisper.ui.tk.overlay.overlay_hud.stages._set_mode import _set_mode
from wisper.ui.tk.overlay.overlay_hud.stages._stage_later import _stage_later


class OverlayHUD:
    """
    Glass-like floating dictation HUD anchored at the bottom-center of the primary work area.
    Appear animation: drop rises from below → morphs into panel (PIL frames).
    Transparency via wm_attributes('-transparentcolor') + GDI chroma key.
    """

    __init__ = __init__
    create_window = create_window
    _build_pill = _build_pill
    start = start
    show = show
    hide = hide
    update = update
    processing = processing
    final = final
    inserting = inserting
    inserted = inserted
    flash = flash
    schedule = schedule
    close = close
    _on_show = _on_show
    _on_hide = _on_hide
    _cancel_pending = _cancel_pending
    _is_current = _is_current
    _set_mode = _set_mode
    _on_update = _on_update
    _on_processing = _on_processing
    _on_final = _on_final
    _present_final = _present_final
    _request_insertion = _request_insertion
    _maybe_insert = _maybe_insert
    _finish_insertion = _finish_insertion
    _maybe_complete = _maybe_complete
    _stage_later = _stage_later
    _timer_precision = _timer_precision
    _on_destroy = _on_destroy
    _ensure_animation = _ensure_animation
    _tick = _tick
    _update_bars = _update_bars
    _start_type = _start_type
    _update_text = _update_text
    _visible_text = _visible_text
