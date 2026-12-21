# dictation — push-to-talk: hotkey, capture, state machine, injection

Push-to-talk dictation: hotkey, microphone capture, the state machine that turns audio into text, and text injection.

- `audio_capture/` — 16 kHz mono microphone capture.
- `hotkey/` — global hold-to-talk hotkey listener.
- `orchestrator/` — the dictation state machine and its helpers.
- `text_injector.py` — types unicode text at the cursor.
