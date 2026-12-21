# dictation/orchestrator — state machine turning audio into dictated text

State machine IDLE → CAPTURE → FINALISE → INJECT → IDLE that turns audio chunks and tokens into dictated text.

- `capture/` — key press, release, cancel and the partial-transcription loop.
- `chunking/` — cutting the audio into chunks at sentence ends, word gaps or pauses.
- `constants.py` — wake-word and note regexes, sentence ends and timing limits.
- `init.py` — constructor: collaborators, options and capture state.
- `orchestrator.py` — the `Orchestrator` class: attaches its methods.
- `routing/` — sends the final text to the note, app launcher or injector.
- `text/` — decoding, buffering and previewing chunk text.
- `tokens/` — helpers over timed tokens.
