# meetings/capture/track_writer — writes mono 16 kHz WAV files

Writes PCM16 blocks of any rate and channel count as mono 16 kHz WAV files of a bounded length.

- `track_writer.py` — the TrackWriter class.
- `init.py` — sets up the writer state and the stored track format.
- `append.py` — appends PCM, converting it to mono 16 kHz when needed.
- `_mono16k.py` — averages channels and resamples to 16 kHz, keeping the resampler state.
- `_write.py` — writes mono 16 kHz PCM, opening a new chunk when needed.
- `close.py` — ends the time range, flushing what the resampler holds back.
- `_close_file.py` — closes the current chunk and saves.
