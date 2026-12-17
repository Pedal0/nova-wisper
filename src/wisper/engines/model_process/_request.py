def _request(self, method, samples, sample_rate):
    with self._lock:
        self._load()
        connection = None
        try:
            with self._state_lock:
                if not self._enabled or self._connection is None:
                    raise InterruptedError("Dictation suspended")
                connection = self._connection
            connection.send((method, samples, sample_rate))
            return self._receive(connection, 180)
        except Exception:
            with self._state_lock:
                if connection is not None and connection is self._connection:
                    self.unload()
            raise
