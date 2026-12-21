import uuid
from datetime import datetime
from pathlib import Path

from wisper.shared.files.write_json import write_json


def create_meeting(root: Path, title: str = "") -> Path:
    now = datetime.now().astimezone()
    folder = root / (now.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    write_json(folder / "meeting.json", {
        "version": 1, "id": folder.name, "title": title.strip() or "Réunion " + now.strftime("%d/%m/%Y %H:%M"),
        "created_at": now.isoformat(), "state": "recording", "duration": 0,
        "tracks": [], "segments": [], "speakers": {}, "warnings": [],
    })
    return folder
