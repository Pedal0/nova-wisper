# meetings/worker — resumable speaker turns and ASR, disposable process

Incremental, resumable speaker turns and ASR in a disposable process.

- `constants.py` — voice-matching thresholds, sentence ends, and the longest passage and closing pause.
- `run_meeting.py` — the process entry point: diarizes and transcribes each track continuously until done or cancelled.
- `meeting_variant.py` — picks the Transcribe variant to load and warns when another is used.
- `audio/` — reading, resampling and windowing meeting audio.
- `voices/` — speaker attribution, overlap handling and echo detection.
- `passages/` — which audio each track decodes next, and the passages it yields.
- `text/` — cutting decoded words at sentence ends.
