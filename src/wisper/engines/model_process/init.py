from __future__ import annotations

import threading
from pathlib import Path


def __init__(self, config, root: Path):
    self.config, self.root = config, root
    self.backend = config.backend
    self._process = self._connection = None
    self._lock = threading.RLock()
    self._state_lock = threading.RLock()
    self._enabled = True
