"""Keep the PyTorch allocator outside the UI so unloading actually returns RAM."""
from __future__ import annotations

import multiprocessing as mp
from pathlib import Path
import threading
import time


def _serve(connection, config, root):
    from wisper.transcriber import create_transcriber
    try:
        engine = create_transcriber(config, root)
        connection.send((True, engine.backend))
        while True:
            payload = connection.recv()
            try:
                connection.send((True, engine.transcribe(*payload)))
            except Exception as exc:
                connection.send((False, str(exc)))
    except (EOFError, BrokenPipeError):
        pass
    except Exception as exc:
        try:
            connection.send((False, str(exc)))
        except (EOFError, BrokenPipeError):
            pass
    finally:
        connection.close()


class ModelProcess:
    def __init__(self, config, root: Path):
        self.config, self.root = config, root
        self.backend = config.backend
        self._process = self._connection = None
        self._lock = threading.RLock()
        self._state_lock = threading.RLock()
        self._enabled = True

    @property
    def loaded(self):
        with self._state_lock:
            return self._process is not None and self._process.is_alive()

    def _receive(self, connection, timeout):
        deadline = time.monotonic() + timeout
        try:
            while not connection.poll(.1):
                if not self._enabled:
                    raise InterruptedError("Dictée suspendue")
                if time.monotonic() > deadline:
                    raise TimeoutError("Le moteur de transcription ne répond pas.")
            ok, result = connection.recv()
        except (EOFError, OSError) as exc:
            raise RuntimeError("Le processus de transcription s’est arrêté.") from exc
        if not ok:
            raise RuntimeError(result)
        return result

    def resume(self):
        with self._state_lock:
            self._enabled = True

    def _load(self):
        with self._lock:
            with self._state_lock:
                if not self._enabled:
                    raise InterruptedError("Dictée suspendue")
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
                self.unload()
                raise

    def transcribe(self, samples, sample_rate=16000):
        with self._lock:
            self._load()
            try:
                with self._state_lock:
                    if not self._enabled or self._connection is None:
                        raise InterruptedError("Dictée suspendue")
                    connection = self._connection
                connection.send((samples, sample_rate))
                return self._receive(connection, 180)
            except Exception:
                self.unload()
                raise

    def unload(self):
        # Interrupt an in-flight RPC before the orchestrator joins its decoder.
        with self._state_lock:
            self._enabled = False
            if self._process:
                if self._process.pid and self._process.is_alive():
                    self._process.terminate()
                    self._process.join(5)
                if self._process.pid and self._process.is_alive():
                    raise RuntimeError("Impossible d’arrêter le moteur de dictée")
                self._process.close()
                self._connection.close()
            self._process = self._connection = None
