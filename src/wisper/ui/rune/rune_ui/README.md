# ui/rune/rune_ui — the RuneUI class, one file per method

The `RuneUI` class: one file per method, attached in `rune_ui.py`.

- `rune_ui.py` — the class, assembling its methods.
- `init.py` — constructor starting the UI process and its reader thread.
- `start.py` — waits until the UI says it is ready.
- `send.py` — writes one JSON line to the UI.
- `stop.py` — asks the UI to quit, then kills it if it does not.
- `wait.py` — waits for the UI process to exit.
- `_read.py` — reader thread turning UI lines into events.
