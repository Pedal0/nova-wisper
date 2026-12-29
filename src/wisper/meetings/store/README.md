# meetings/store — local meeting documents, atomic JSON updates

Local meeting documents. Audio is streamed separately; JSON updates are atomic.

- `read_json.py` — reads a versioned JSON document, retrying while Windows denies access.
- `read_meeting.py` — reads and validates a meeting, merging its capture checkpoint.
- `create_meeting.py` — creates a meeting folder with an empty document.
- `meetings.py` — lists readable meetings, newest first.
- `delete_meeting.py` — removes a meeting folder, keeping the manifest until the audio is gone.
- `local_audio.py` — resolves a WAV name inside a meeting folder.
- `recover_meeting.py` — recovers an interrupted meeting from its WAV headers.
- `edit_segment.py` — edits a segment's text or speaker and refreshes voice references.
- `redirect_channels.py` — points the diarizer channels of a merged speaker at the one kept.
