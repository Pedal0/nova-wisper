# dictation/orchestrator/capture — capture lifecycle of the orchestrator

Capture lifecycle of the orchestrator.

- `_join_partial.py` — waits for the partial thread to finish.
- `_partial_loop.py` — partial-transcription thread loop with error abort.
- `cancel.py` — stops capture and decoding, discarding pending text.
- `on_press.py` — key down: starts the microphone and the partial loop.
- `on_release.py` — key up: finalises, decodes the tail and routes the text.
