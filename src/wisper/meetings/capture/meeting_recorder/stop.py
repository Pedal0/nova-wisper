def stop(self) -> None:
    with self._stop_lock:
        if not self._finished:
            self._finish()
            self._finished = True
