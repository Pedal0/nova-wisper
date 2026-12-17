# src/wisper

The Nova push-to-talk dictation app: hotkey, microphone, local transcription, text injection, meetings and the UI around them.

- `api_key.py` — Windows DPAPI protection for the meeting summary API key.
- `app.py` — entry point: wires config, model, hotkey, tray and meetings together.
- `audio_capture.py` — 16 kHz mono microphone capture.
- `cohere_transcriber.py` — Cohere Transcribe model loading and transcription.
- `config.py` — the `Config` dataclass, YAML load/save and API URL checks.
- `free_models.py` — OpenRouter free-model fallback for the summary calls.
- `hotkey.py` — global push-to-talk hotkey listener.
- `html_clipboard.py` — Windows rich (HTML) clipboard writer.
- `injector.py` — types unicode text at the cursor.
- `instance.py` — Windows session mutex for the single running instance.
- `launcher.py` — voice-command extraction and application launching.
- `logging_setup.py` — console and rotating-file logging setup.
- `meeting_capture.py` — two WASAPI input streams written to disk.
- `meeting_import.py` — local transcript and audio/video imports.
- `meeting_models.py` — pinned ONNX assets for the meeting speaker pipeline.
- `meeting_store.py` — local meeting documents with atomic JSON updates.
- `meeting_summary.py` — structured meeting minutes sent to the configured API.
- `meeting_worker.py` — incremental speaker turns and ASR in a disposable process.
- `meetings.py` — meeting lifecycle and Tk review windows.
- `model_assets.py` — local model paths and revision-pinned Cohere checkpoints.
- `model_process.py` — keeps the model in a child process so unloading returns RAM.
- `notes.py` — dictated notes manager.
- `orchestrator.py` — turns audio chunks and tokens into dictated text.
- `overlay/` — the recording overlay and halo.
- `rune_tray.py` — tray menu in the Rune UI.
- `settings.py` — the Tk settings window.
- `tk_host.py` — withdrawn Tk root on its own thread for tkinter windows.
- `transcriber.py` — Parakeet (sherpa-onnx) transcriber.
- `tray.py` — system tray icon and startup registration.
- `ui_bridge.py` — JSON-line link to nova-ui.exe (Rune).
- `windows_ui.py` — shared native Tk widgets for settings and meeting windows.
