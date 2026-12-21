# meetings/worker/passages — continuous per-track transcription passages

Continuous transcription of each track: which audio to decode next, and the passages it yields.

- `ready_until.py` — end of a track's audio whose speaker turns are known.
- `next_window.py` — the next passage to decode after the cursor, and whether it is closed.
- `add_segment.py` — adds one transcribed passage with the voice of the turn it falls in.
- `resume_old_meeting.py` — carries a meeting begun before continuous transcription on after its last passage.
