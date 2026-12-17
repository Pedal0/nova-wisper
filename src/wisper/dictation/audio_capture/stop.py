from __future__ import annotations

import numpy as np


def stop(self, start: int = 0) -> np.ndarray:
    """Clean stop: close the stream and return its uncommitted tail."""
    self._capturing = False
    if self._stream is not None:
        stream = self._stream
        self._stream = None
        try:
            stream.stop()
        finally:
            stream.close()
    return self._drain(start)
