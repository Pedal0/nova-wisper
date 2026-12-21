# dictation/audio_capture — 16 kHz mono microphone capture

16 kHz mono microphone capture whose callback only accumulates frames.

- `_callback.py` — sounddevice callback: hands the frames to `_on_frames`.
- `_discard_before.py` — drops buffered samples before an absolute offset.
- `_drain.py` — returns the remaining buffer and clears it.
- `_on_frames.py` — appends one block of frames while capturing.
- `audio_capture.py` — the `AudioCapture` class: attaches its methods.
- `init.py` — constructor: sample rate, device and buffers.
- `snapshot.py` — copies the uncommitted tail, releasing frames before an offset.
- `start.py` — opens the input stream and starts capturing.
- `stop.py` — closes the stream and returns the uncommitted tail.
