from __future__ import annotations


def wait(self) -> int | None:
    return self._proc.wait()
