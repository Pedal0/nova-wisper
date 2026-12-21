# dictation/hotkey — hold-to-talk global hotkey

Hold-to-talk global hotkey: a blocking hook that swallows the push-to-talk key.

- `_dispatch.py` — runs a press or release callback on a daemon thread.
- `_handle_blocking.py` — hook callback: tracks the key and lets other keys through.
- `constants.py` — EN/FR key name aliases.
- `hotkey_listener.py` — the `HotkeyListener` class: attaches its methods.
- `init.py` — constructor: normalises the hotkey name and stores callbacks.
- `start.py` — installs the suppressing keyboard hook.
- `stop.py` — removes the keyboard hook.
