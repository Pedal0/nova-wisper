# startup/nova_app/build — NovaApp methods that build its parts

Methods of `NovaApp` that build its parts, called in order by `run`.

- `_build_ui.py` — microphone capture, text injector, then the Rune or tkinter interface; returns False when Rune does not start.
- `_build_features.py` — notes, launcher, orchestrator and hotkey.
- `_build_windows.py` — overlay window, meetings, settings and tray.
