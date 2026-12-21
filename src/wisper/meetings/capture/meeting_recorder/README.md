# meetings/capture/meeting_recorder — records microphone and system audio

Records microphone and system audio into a meeting folder.

- `meeting_recorder.py` — the MeetingRecorder class.
- `init.py` — sets up recorder state.
- `_save.py` — writes the capture checkpoint.
- `start.py` — opens both streams and starts the writer thread.
- `_write_loop.py` — drains the queue to disk and watches free space.
- `stop.py` — stops once, under a lock.
- `_finish.py` — closes streams, joins the writer and records the final state.
- `check.py` — reports silent or stopped sources.
