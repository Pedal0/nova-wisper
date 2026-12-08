import threading
import time
from pathlib import Path

import psutil
import pytest

from wisper.config import Config
from wisper.model_process import ModelProcess


def fake_engine(connection, config, root):
    connection.send((True, "fake"))
    while True:
        samples, rate = connection.recv()
        if samples == "block":
            connection.recv()
        else:
            connection.send((True, samples))


def test_unload_interrupts_decode_and_process_can_be_recreated(monkeypatch):
    monkeypatch.setattr("wisper.model_process._serve", fake_engine)
    engine = ModelProcess(Config(), Path.cwd())
    try:
        assert engine.transcribe("first") == "first"
        pid = engine._process.pid
        errors = []
        def decode():
            try:
                engine.transcribe("block")
            except (RuntimeError, OSError) as exc:
                errors.append(exc)
        thread = threading.Thread(target=decode)
        thread.start()
        time.sleep(.2)
        engine.unload()
        thread.join(3)
        assert not thread.is_alive() and errors
        assert not engine.loaded
        with pytest.raises(InterruptedError):
            engine.transcribe("must stay suspended")
        engine.resume()
        assert engine.transcribe("second") == "second"
        assert engine._process.pid != pid
    finally:
        engine.unload()


def test_load_starts_engine_eagerly_and_unload_ends_process(monkeypatch):
    monkeypatch.setattr("wisper.model_process._serve", fake_engine)
    engine = ModelProcess(Config(), Path.cwd())
    try:
        engine.unload()  # as after a pause
        engine.load()
        assert engine.loaded and engine.backend == "fake"
        pid = engine._process.pid
        engine.unload()
        assert not engine.loaded and not psutil.pid_exists(pid)
    finally:
        engine.unload()
