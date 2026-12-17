import multiprocessing as mp

from wisper.engines.model_process._serve import _serve


def _load(self):
    with self._lock:
        with self._state_lock:
            if not self._enabled:
                raise InterruptedError("Dictation suspended")
            if self.loaded:
                return
            if self._process:
                self.unload()
                self._enabled = True
            ctx = mp.get_context("spawn")
            self._connection, child = ctx.Pipe()
            self._process = ctx.Process(target=_serve, args=(child, self.config, self.root), daemon=True)
            try:
                self._process.start()
            finally:
                child.close()
            connection = self._connection
        try:
            self.backend = self._receive(connection, 180)
        except Exception:
            with self._state_lock:
                # An interrupted preload must not undo a newer resume request.
                if connection is self._connection:
                    self.unload()
            raise
