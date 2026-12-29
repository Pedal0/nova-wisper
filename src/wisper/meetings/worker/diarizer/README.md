# meetings/worker/diarizer — who speaks when, voices remembered across files

The `SpeakerDiarizer` class around NVIDIA Nemotron 3 Diarization: one file per method. It only gives anonymous channels; `../voices/` turns them into meeting speakers.

- `speaker_diarizer.py` — the class, assembling its methods.
- `init.py` — loads the model on the CPU and starts with no voice in memory.
- `activity.py` — probability that each voice speaks in the next samples of a track.
- `remember.py` — keeps the voices in memory in a file of the meeting.
- `recall.py` — takes them back when the meeting resumes.
- `constants.py` — frame size, look-ahead and memory sizes.
