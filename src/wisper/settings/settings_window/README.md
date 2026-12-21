# settings/settings_window — the SettingsWindow class, one file per method

The `SettingsWindow` class: one file per method, attached in `settings_window.py`.

- `settings_window.py` — the class, assembling its methods.
- `init.py` — constructor storing callbacks, paths and the optional Rune publisher.
- `open_window.py` — opens the window, via Rune when a publisher is set, else tkinter.
- `public_state.py` — builds the JSON-safe state Rune draws.
- `save.py` — Rune's Enregistrer: validates, applies and publishes the result.
- `_apply.py` — converts and validates values, then saves the config, key and startup entry.
- `_open.py` — builds the tkinter window.
- `_choose_folder.py` — folder picker for the meetings directory.
- `close.py` — destroys the tkinter window.
- `_save.py` — the tkinter Enregistrer button.
