import queue
import sys
from pathlib import Path

import pytest

from wisper.ui.rune.find_ui_exe import find_ui_exe
from wisper.ui.rune.rune_pill import RunePill
from wisper.ui.rune.rune_ui.rune_ui import RuneUI

FAKE = [sys.executable, str(Path(__file__).with_name("fake_ui.py"))]


@pytest.fixture
def events():
    return queue.Queue()


def start_fake(tmp_path, events, *args, exits=None):
    ui = RuneUI(FAKE + list(args), tmp_path / "nova-ui.log", on_event=events.put,
                on_exit=(exits.put if exits else lambda code: None))
    return ui


def next_echo(events):
    while True:
        event = events.get(timeout=5)
        if event.get("e") == "echo":
            return event["msg"]


def test_start_reads_ready(tmp_path, events):
    ui = start_fake(tmp_path, events)
    try:
        assert ui.start(timeout=5) is True
    finally:
        ui.stop()


def test_utf8_round_trip(tmp_path, events):
    ui = start_fake(tmp_path, events)
    try:
        ui.start(timeout=5)
        ui.send("pill.text", text="dictée 🎙")
        assert next_echo(events) == {"t": "pill.text", "text": "dictée 🎙"}
    finally:
        ui.stop()


def test_non_json_stdout_is_skipped(tmp_path, events):
    ui = start_fake(tmp_path, events)
    try:
        ui.start(timeout=5)
        ui.send("pill.show")
        assert next_echo(events) == {"t": "pill.show"}
        seen = [events.get_nowait() for _ in range(events.qsize())]
        assert all(isinstance(e, dict) for e in seen)
    finally:
        ui.stop()


def test_messages_before_ready_are_delivered(tmp_path, events):
    ui = start_fake(tmp_path, events)
    try:
        ui.send("pill.text", text="avant")
        ui.start(timeout=5)
        assert next_echo(events) == {"t": "pill.text", "text": "avant"}
    finally:
        ui.stop()


def test_ui_exit_calls_on_exit(tmp_path, events):
    exits = queue.Queue()
    ui = start_fake(tmp_path, events, "--die-after", "1", exits=exits)
    ui.start(timeout=5)
    ui.send("pill.show")
    assert exits.get(timeout=5) == 3
    assert ui.wait() == 3


def test_stop_ends_process(tmp_path, events):
    ui = start_fake(tmp_path, events)
    ui.start(timeout=5)
    ui.stop()
    assert ui.wait() == 0
    ui.send("pill.show")  # a closed pipe is ignored, never raises


def test_find_ui_exe_respects_nova_ui_tk(tmp_path, monkeypatch):
    exe = tmp_path / "ui" / "target" / "release" / "nova-ui.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ")
    monkeypatch.delenv("NOVA_UI", raising=False)
    assert find_ui_exe(tmp_path) == exe
    monkeypatch.setenv("NOVA_UI", "tk")
    assert find_ui_exe(tmp_path) is None
    monkeypatch.delenv("NOVA_UI")
    exe.unlink()
    assert find_ui_exe(tmp_path) is None


def test_rune_pill_sends_its_width_then_flashes(tmp_path, events):
    ui = start_fake(tmp_path, events)
    try:
        ui.start(timeout=5)
        pill = RunePill(ui, width=260)
        assert next_echo(events) == {"t": "pill.config", "width": 380}  # two lines need room: 380 px at least
        pill.flash("Nova en pause", duration_ms=1500)
        assert next_echo(events) == {"t": "pill.flash", "text": "Nova en pause", "ms": 1500}
        # The orchestrator's stages after release (PR #9) reach the pill as phases.
        pill.processing()
        pill.final("Bonjour.")
        pill.inserting()
        pill.inserted()
        assert [next_echo(events) for _ in range(4)] == [
            {"t": "pill.phase", "phase": "processing"}, {"t": "pill.phase", "phase": "final", "text": "Bonjour."},
            {"t": "pill.phase", "phase": "inserting"}, {"t": "pill.phase", "phase": "inserted"}]
    finally:
        ui.stop()
