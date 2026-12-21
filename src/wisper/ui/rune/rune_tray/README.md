# ui/rune/rune_tray — the tray menu in the Rune UI

The tray menu in the Rune UI: same constructor as TrayApp, state pushed to nova-ui as `tray` messages.

- `rune_tray.py` — the `RuneTray` class, assembling its methods.
- `init.py` — constructor storing callbacks and menu state.
- `push.py` — sends the menu state to the UI.
- `run_detached.py` — pushes the first state.
- `refresh.py` — redraws the menu after a meeting change.
- `stop.py` — nothing to stop on the Python side.
- `handle.py` — handles one click from the native menu.
- `_run_busy.py` — runs a slow action on a thread while the menu shows it busy.
