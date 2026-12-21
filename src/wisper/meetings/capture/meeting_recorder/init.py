import queue
import threading
from pathlib import Path


def __init__(self, folder: Path | None, microphone: str = "", output: str = ""):
    self.folder, self.microphone, self.output = folder, microphone, output
    self.levels = {"microphone": 0.0, "system": 0.0}
    self.error = ""
    self.free_bytes = 0
    self.started = 0.0
    self.active = False
    self._audio = None
    self._streams = []
    self._queue = queue.Queue(maxsize=256)
    self._stop = threading.Event()
    self._writer = None
    self._writers = {}
    self._data = None
    self._stop_lock = threading.Lock()
    self._finished = False
    self._last_frame = {"microphone": 0.0, "system": 0.0}
