# src/wisper — the Nova push-to-talk dictation app

The Nova push-to-talk dictation app: hotkey, microphone, local transcription, text injection, meetings and the UI around them.

- `app.py` — entry point: `freeze_support` for child processes, then `startup.main`.
- `config/` — the `Config` dataclass and reading or writing `config.yaml`.
- `dictation/` — push-to-talk dictation: hotkey, microphone, state machine, text injection, wake word and voice-command routing (regexes in `dictation/orchestrator/constants.py`).
- `engines/` — the speech engines (Parakeet, Cohere), their model files and the child process that hosts them.
- `launcher/` — voice-command extraction, the LLM call and the application launcher.
- `meetings/` — meeting features: manager, document store, voices, speaker models and audio capture.
- `notes/` — voice notes storage, notepad window and Rune publishing.
- `settings/` — the Paramètres window: settings tables, model statuses and the window class.
- `shared/` — helpers used by several parts: files, HTTP, API key, logging, clipboard, startup entry.
- `startup/` — `main`, the `--check-*` modes and `NovaApp`, which wires config, model, hotkey, tray and meetings together.
- `ui/` — the Rune bridge and the tkinter tray, overlay and shared windows.
