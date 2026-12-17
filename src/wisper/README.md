# src/wisper

The Nova push-to-talk dictation app: hotkey, microphone, local transcription, text injection, meetings and the UI around them.

- `app.py` — entry point: wires config, model, hotkey, tray and meetings together.
- `audio_capture.py` — 16 kHz mono microphone capture.
- `config/` — the `Config` dataclass and reading or writing `config.yaml`.
- `engines/` — the speech engines (Parakeet, Cohere), their model files and the child process that hosts them.
- `hotkey.py` — global push-to-talk hotkey listener.
- `injector.py` — types unicode text at the cursor.
- `launcher.py` — voice-command extraction and application launching.
- `meeting_capture.py` — two WASAPI input streams written to disk.
- `meeting_import.py` — local transcript and audio/video imports.
- `meeting_models.py` — pinned ONNX assets for the meeting speaker pipeline.
- `meeting_store.py` — local meeting documents with atomic JSON updates.
- `meeting_summary.py` — structured meeting minutes sent to the configured API.
- `meeting_worker.py` — incremental speaker turns and ASR in a disposable process.
- `meetings.py` — meeting lifecycle and Tk review windows.
- `notes.py` — dictated notes manager.
- `orchestrator.py` — turns audio chunks and tokens into dictated text.
- `overlay/` — the recording overlay and halo.
- `rune_tray.py` — tray menu in the Rune UI.
- `settings.py` — the Tk settings window.
- `shared/` — helpers used by several parts: files, HTTP, API key, logging, clipboard, startup entry.
- `tk_host.py` — withdrawn Tk root on its own thread for tkinter windows.
- `tray.py` — system tray icon.
- `ui_bridge.py` — JSON-line link to nova-ui.exe (Rune).
- `windows_ui.py` — shared native Tk widgets for settings and meeting windows.
