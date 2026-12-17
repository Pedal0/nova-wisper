def resume(self):
    with self._state_lock:
        self._enabled = True
