# ui/tk/overlay/overlay_hud/animation — OverlayHUD methods that animate the capsule

Methods of `OverlayHUD` that animate the capsule.

- `_timer_precision.py` — requests 1 ms timer resolution while animating.
- `_on_destroy.py` — releases the halo and the timers.
- `_ensure_animation.py` — starts the tick loop if needed.
- `_tick.py` — one frame of the 60 fps loop.
- `_update_bars.py` — moves the wave bars.
- `_start_type.py` — starts the typewriter reveal.
- `_update_text.py` — advances the typewriter reveal.
- `_visible_text.py` — truncates the text to the available width.
