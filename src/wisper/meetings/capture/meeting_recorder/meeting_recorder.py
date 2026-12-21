from wisper.meetings.capture.meeting_recorder.init import __init__
from wisper.meetings.capture.meeting_recorder._save import _save
from wisper.meetings.capture.meeting_recorder.start import start
from wisper.meetings.capture.meeting_recorder._write_loop import _write_loop
from wisper.meetings.capture.meeting_recorder.stop import stop
from wisper.meetings.capture.meeting_recorder._finish import _finish
from wisper.meetings.capture.meeting_recorder.check import check


class MeetingRecorder:
    __init__ = __init__
    _save = _save
    start = start
    _write_loop = _write_loop
    stop = stop
    _finish = _finish
    check = check
