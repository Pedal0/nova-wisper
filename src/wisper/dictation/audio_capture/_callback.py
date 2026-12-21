from __future__ import annotations


def _callback(self, indata, frames, time, status) -> None:  # noqa: ANN001
    self._on_frames(indata)
