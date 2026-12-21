def loaded(self):
    with self._state_lock:
        return self._process is not None and self._process.is_alive()
