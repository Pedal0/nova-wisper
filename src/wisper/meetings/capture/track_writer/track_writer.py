from wisper.meetings.capture.track_writer.init import __init__
from wisper.meetings.capture.track_writer.append import append
from wisper.meetings.capture.track_writer._mono16k import _mono16k
from wisper.meetings.capture.track_writer._write import _write
from wisper.meetings.capture.track_writer.close import close
from wisper.meetings.capture.track_writer._close_file import _close_file


class TrackWriter:
    """Writes PCM16 blocks of any rate and channel count as mono 16 kHz WAV files of `seconds` each."""

    __init__ = __init__
    append = append
    _mono16k = _mono16k
    _write = _write
    close = close
    _close_file = _close_file
