from wisper.dictation.audio_capture._callback import _callback
from wisper.dictation.audio_capture._discard_before import _discard_before
from wisper.dictation.audio_capture._drain import _drain
from wisper.dictation.audio_capture._on_frames import _on_frames
from wisper.dictation.audio_capture.init import __init__
from wisper.dictation.audio_capture.snapshot import snapshot
from wisper.dictation.audio_capture.start import start
from wisper.dictation.audio_capture.stop import stop


class AudioCapture:
    """16kHz mono microphone capture. The callback only accumulates frames."""

    __init__ = __init__
    _on_frames = _on_frames
    _callback = _callback
    _discard_before = _discard_before
    snapshot = snapshot
    _drain = _drain
    start = start
    stop = stop
