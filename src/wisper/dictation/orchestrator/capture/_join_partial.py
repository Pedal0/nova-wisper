from __future__ import annotations


def _join_partial(self) -> None:
    if self._partial_thread is not None:
        # Never race a preview with final decoding or model unload.
        self._partial_thread.join()
        self._partial_thread = None
