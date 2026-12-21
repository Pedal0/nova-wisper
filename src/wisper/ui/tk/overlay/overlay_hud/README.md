# ui/tk/overlay/overlay_hud — floating dictation HUD, one file per method

Glass-like floating dictation HUD: one file per method, attached in `overlay_hud.py`.

- `overlay_hud.py` — the class, assembling its methods.
- `build/` — constructor, window creation and canvas items.
- `api/` — the public calls made by the dictation flow.
- `stages/` — the dictation stages shown on the main thread.
- `animation/` — the 60 fps tick, timer precision, wave bars and typewriter text.
