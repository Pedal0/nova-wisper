from wisper.meetings.worker.diarizer.activity import activity
from wisper.meetings.worker.diarizer.init import __init__
from wisper.meetings.worker.diarizer.recall import recall
from wisper.meetings.worker.diarizer.remember import remember


class SpeakerDiarizer:
    """Who speaks when, on up to 8 channels per track, one channel per voice from the first file to the last."""

    __init__ = __init__
    activity = activity
    recall = recall
    remember = remember
