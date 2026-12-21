# meetings/worker/audio — reading and windowing meeting WAV audio

Reading and windowing meeting WAV audio.

- `read_audio.py` — reads a PCM16 WAV range as mono float samples.
- `audio16.py` — reads a WAV range resampled to 16 kHz.
- `audio_window.py` — reads bounded context across PCM chunks, leaving clock gaps silent.
- `at_least_half_second.py` — pads audio to at least half a second.
