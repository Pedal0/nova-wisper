# startup — starting Nova: arguments, config, checks, wiring

Starting Nova: argument parsing, logging and config, the `--check-*` modes and the `NovaApp` wiring.

- `main.py` — the `main()` entry point: parses arguments, loads config, starts the model process and runs a check or the app.
- `check_audio.py` — `--check-audio`: transcribes a local WAV and exits.
- `check_meeting.py` — `--check-meeting`: processes a local meeting folder in a child process and exits.
- `constants.py` — the tray "Model" entries.
- `_model_config.py` — config with the backend and model of a tray model key.
- `_model_key.py` — tray model key of a config.
- `_root.py` — project root: exe directory (frozen) or working directory (dev).
- `nova_app/` — the `NovaApp` class: builds the UI and features, handles events and runs until quit.
