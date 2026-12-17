# meetings/worker/voices

Speaker attribution, overlaps and echo detection for meeting chunks.

- `speaker_for.py` — matches a voice vector to a meeting speaker or creates one.
- `collapse_overlaps.py` — keeps mixed speech once, unassigned.
- `diarize_chunk.py` — splits a chunk into speaker segments awaiting ASR.
- `echo_pair.py` — tests whether two segments are the same speech picked up twice.
- `flag_echoes.py` — marks microphone segments that duplicate system audio.
