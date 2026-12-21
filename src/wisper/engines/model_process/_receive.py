import time


def _receive(self, connection, timeout):
    deadline = time.monotonic() + timeout
    try:
        while not connection.poll(.1):
            if not self._enabled:
                raise InterruptedError("Dictation suspended")
            if time.monotonic() > deadline:
                raise TimeoutError("The transcription engine is not responding.")
        ok, result = connection.recv()
    except InterruptedError:
        raise
    except (EOFError, OSError) as exc:
        if connection is not self._connection:
            raise InterruptedError("Dictation suspended") from exc
        raise RuntimeError("The transcription process stopped.") from exc
    if not ok:
        raise RuntimeError(result)
    return result
