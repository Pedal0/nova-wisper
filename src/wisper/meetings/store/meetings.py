import logging
from pathlib import Path

from wisper.meetings.store.read_meeting import read_meeting


def meetings(root: Path):
    for path in sorted(root.glob("*/meeting.json"), reverse=True):
        try:
            yield path.parent, read_meeting(path)
        except (OSError, ValueError):
            logging.getLogger(__name__).warning("Réunion illisible ignorée : %s", path)
