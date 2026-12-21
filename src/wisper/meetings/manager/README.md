# meetings/manager — meeting lifecycle and Tk review windows

Meeting lifecycle and Tk review windows. All Tk work stays on the UI thread: every widget call runs there, and background work hands results back through the scheduler.

- `constants.py` — the preflight notice shown before recording.
- `stand_ins/` — small widget stand-ins used when Rune draws the window.
- `meeting_manager/` — the `MeetingManager` class and its methods.
