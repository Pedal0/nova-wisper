def unload(self):
    # Interrupt an in-flight RPC before the orchestrator joins its decoder.
    with self._state_lock:
        self._enabled = False
        if self._process:
            if self._process.pid and self._process.is_alive():
                self._process.terminate()
                self._process.join(5)
            if self._process.pid and self._process.is_alive():
                raise RuntimeError("Could not stop the dictation engine")
            self._process.close()
            self._connection.close()
        self._process = self._connection = None
