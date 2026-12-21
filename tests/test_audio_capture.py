import numpy as np
import pytest
from types import SimpleNamespace

from wisper.dictation.audio_capture.audio_capture import AudioCapture


def test_failed_stream_start_releases_microphone(monkeypatch):
    closed = []
    def start():
        raise RuntimeError("device failed")
    monkeypatch.setattr("wisper.dictation.audio_capture.start.sd.InputStream", lambda **kwargs: SimpleNamespace(
        start=start, close=lambda: closed.append(True)))
    cap = AudioCapture()
    with pytest.raises(RuntimeError, match="device failed"):
        cap.start()
    assert closed == [True] and cap._stream is None and not cap._capturing


def test_failed_stream_stop_still_closes_microphone():
    closed = []
    def stop():
        raise RuntimeError("device stopped responding")
    cap = AudioCapture()
    cap._capturing = True
    cap._stream = SimpleNamespace(stop=stop, close=lambda: closed.append(True))
    with pytest.raises(RuntimeError, match="device stopped"):
        cap.stop()
    assert closed == [True] and cap._stream is None and not cap._capturing


def test_frames_accumulate_in_buffer():
    cap = AudioCapture(sample_rate=16000)
    cap._capturing = True
    cap._on_frames(np.ones((100, 1), dtype=np.float32))
    cap._on_frames(np.ones((50, 1), dtype=np.float32))
    snap = cap.snapshot()
    assert snap.shape == (150,)
    assert snap.dtype == np.float32


def test_stop_returns_full_buffer_and_resets_flag():
    cap = AudioCapture(sample_rate=16000)
    cap._capturing = True
    cap._on_frames(np.ones((200, 1), dtype=np.float32))
    full = cap._drain()  # logique de stop sans vrai stream
    assert full.shape == (200,)
    # apres drain, un nouveau snapshot repart a zero
    assert cap.snapshot().shape == (0,)


def test_frames_ignored_when_not_capturing():
    cap = AudioCapture(sample_rate=16000)
    cap._capturing = False
    cap._on_frames(np.ones((100, 1), dtype=np.float32))
    assert cap.snapshot().shape == (0,)


def test_consumed_audio_is_released_without_losing_the_tail():
    cap = AudioCapture()
    cap._capturing = True
    for start in range(0, 10000, 100):
        cap._on_frames(np.arange(start, start + 100, dtype=np.float32))
    np.testing.assert_array_equal(cap.snapshot(9550), np.arange(9550, 10000, dtype=np.float32))
    assert sum(frame.nbytes for frame in cap._frames) == 450 * 4
    cap._on_frames(np.arange(10000, 10100, dtype=np.float32))
    np.testing.assert_array_equal(cap.stop(9850), np.arange(9850, 10100, dtype=np.float32))
    assert not cap._frames and cap._discarded == 0
