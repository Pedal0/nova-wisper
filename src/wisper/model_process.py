"""Keep the model in a child process so unloading actually returns RAM.

PyTorch on Windows keeps ~2 GiB after a Cohere model is released; ending the
process is the only reliable way to give that memory back.
"""
from __future__ import annotations

import multiprocessing as mp
import logging
from pathlib import Path
import threading
import time


def _serve(connection, config, root):
    from wisper.shared.setup_logging import setup_logging
    from wisper.transcriber import create_transcriber
    # Own file: two processes cannot share one RotatingFileHandler on Windows.
    setup_logging(config.log_level, path=Path(root) / "nova-engine.log")
    try:
        engine = create_transcriber(config, root)
        connection.send((True, engine.backend))
        while True:
            method, samples, rate = connection.recv()
            try:
                if method == "transcribe_timed":
                    # None: this engine (Cohere) has no token timestamps.
                    timed = getattr(engine, "transcribe_timed", None)
                    result = timed(samples, rate) if timed else None
                else:
                    result = engine.transcribe(samples, rate)
                connection.send((True, result))
            except Exception as exc:
                connection.send((False, str(exc)))
    except (EOFError, BrokenPipeError):
        pass  # parent closed the pipe or died: exit and free the model
    except Exception as exc:
        try:
            connection.send((False, str(exc)))
        except (EOFError, BrokenPipeError):
            pass
    finally:
        connection.close()


class ModelProcess:
    """Same interface as the in-process transcribers: load, unload, transcribe, backend."""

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

    def resume(self):
        with self._state_lock:
            self._enabled = True

    def preload(self):
        """Warm the engine without blocking the UI or reopening a paused process."""
        def prepare():
            try:
                self._load()
            except InterruptedError:
                pass
            except Exception:
                logging.getLogger(__name__).exception("Dictation preloading failed")
        threading.Thread(target=prepare, daemon=True).start()

    def load(self):
        """Start the engine now (explicit model switch) rather than on first dictation."""
        self.resume()
        self._load()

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

    def transcribe(self, samples, sample_rate=16000):
        return self._request("transcribe", samples, sample_rate)

    def transcribe_timed(self, samples, sample_rate=16000):
        """(token, start, duration) list, or None when the engine has no timestamps."""
        return self._request("transcribe_timed", samples, sample_rate)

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
