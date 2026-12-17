# meetings/worker

Incremental, resumable speaker turns and ASR in a disposable process.

- `constants.py` — voice-matching thresholds.
- `run_meeting.py` — the process entry point: diarizes and transcribes a meeting until done or cancelled.
- `meeting_variant.py` — picks the Transcribe variant to load and warns when another is used.
- `audio/` — reading, resampling and windowing meeting audio.
- `voices/` — speaker attribution, overlap handling and echo detection.
- `text/` — trimming and continuing text across ASR windows.
