from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _commit(self, text: str, split: int) -> None:
    """Buffer the text of the first `split` samples and drop that audio."""
    self._offset += split
    if text:
        self._committed += (" " if self._committed else "") + self._continued(text)
        self._lowercase_next = False
        logger.debug("Chunk buffered: %r", text)
    self._preview_audio = None
    self._heard = None
