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


def test_preload_never_resumes_a_suspended_engine(monkeypatch):
    monkeypatch.setattr("wisper.model_process._serve", fake_engine)
    engine = ModelProcess(Config(), Path.cwd())
    finished = threading.Event()
    load = engine._load
    def checked_load():
        try:
            load()
        finally:
            finished.set()
    monkeypatch.setattr(engine, "_load", checked_load)
    try:
        engine.unload()
        engine.preload()
        assert finished.wait(5) and not engine.loaded
        finished.clear()
        engine.resume()
        engine.preload()
        assert finished.wait(5) and engine.loaded
        pid = engine._process.pid
        assert engine.transcribe("audio") == "audio" and engine._process.pid == pid
    finally:
        engine.unload()


@pytest.mark.parametrize("phase", ["loading", "decoding"])
def test_interrupted_request_cannot_undo_a_newer_resume(monkeypatch, phase):
    monkeypatch.setattr("wisper.model_process._serve", fake_engine)
    engine = ModelProcess(Config(), Path.cwd())
    entered, finish = threading.Event(), threading.Event()
    errors = []
    if phase == "decoding":
        engine.load()
    receive = engine._receive
    def delayed_receive(connection, timeout):
        if not entered.is_set():
            entered.set()
            assert finish.wait(5)
        return receive(connection, timeout)
    monkeypatch.setattr(engine, "_receive", delayed_receive)
    def request():
        try:
            engine._load() if phase == "loading" else engine.transcribe("old")
        except InterruptedError as exc:
            errors.append(exc)
    thread = threading.Thread(target=request)
    try:
        thread.start()
        assert entered.wait(5)
        engine.unload()
        engine.resume()
        finish.set()
        thread.join(5)
        assert not thread.is_alive() and errors
        assert engine.transcribe("resumed") == "resumed"
    finally:
        finish.set()
        thread.join(5)
        engine.unload()
