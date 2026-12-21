# meetings/capture — two WASAPI streams and one disk writer

Two WASAPI input streams, a bounded callback queue, and a single disk writer.

- `constants.py` — the stored sample rate of every track (16 kHz).
- `devices.py` — lists the WASAPI input and output devices.
- `track_writer/` — writes one track to chunked mono 16 kHz WAV files.
- `meeting_recorder/` — records microphone and system audio into a meeting folder.
