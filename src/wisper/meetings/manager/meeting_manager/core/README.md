# meetings/manager/meeting_manager/core — MeetingManager: data folder, errors, jobs, closing

Methods of `MeetingManager` for data folder, errors, background jobs, ticking and closing.

- `directory.py` — meeting data folder.
- `recording.py` — property telling whether a recording is active.
- `_error.py` — reports an error to the user.
- `_background.py` — runs a job off the UI thread and returns the result on it.
- `_tick.py` — periodic refresh while recording.
- `_finish_activity.py` — clears the busy state after a long job.
- `save_pending.py` — saves an unsaved summary edit.
- `close.py` — closes windows and waits for jobs.
