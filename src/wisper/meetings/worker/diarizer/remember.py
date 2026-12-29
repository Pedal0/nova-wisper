import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def remember(self, path: Path) -> None:
    """Keeps the voices in memory on disk: a cancelled or interrupted meeting then resumes on the same channels."""
    import torch
    partial = path.with_suffix(".tmp")
    try:
        torch.save({source: vars(memory) for source, memory in self._memory.items()}, partial)
        os.replace(partial, path)
    except (OSError, RuntimeError) as exc:  # torch reports a full disk as RuntimeError
        # The previous file, a few seconds older, still resumes on the same channels.
        logger.warning("Voices not kept with the meeting: %s", exc)
