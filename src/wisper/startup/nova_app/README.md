# startup/nova_app — the NovaApp class, one file per method

The `NovaApp` class: one file per method, attached in `nova_app.py`. Its state (flags, lock, UI parts) lives on `self`.

- `nova_app.py` — the class, assembling its methods.
- `init.py` — constructor storing the config, model process and instance, and setting the flags.
- `build/` — builds the UI, the dictation features and the windows.
- `events/` — hotkey, tray, UI and meeting callbacks.
- `lifecycle/` — running, background start and quitting.
