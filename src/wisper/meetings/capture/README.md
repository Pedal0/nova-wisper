# meetings/capture

Two WASAPI input streams, a bounded callback queue, and a single disk writer.

- `devices.py` — lists the WASAPI input and output devices.
- `track_writer/` — writes one track to chunked WAV files.
- `meeting_recorder/` — records microphone and system audio into a meeting folder.
