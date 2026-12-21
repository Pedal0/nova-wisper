from __future__ import annotations

from pathlib import Path
import tempfile

from wisper.meetings.importing._check_cancel import _check_cancel
from wisper.meetings.importing._media import _media
from wisper.meetings.importing._transcript import _transcript
from wisper.meetings.importing.constants import MEDIA_FORMATS
from wisper.meetings.importing.constants import TEXT_FORMATS
from wisper.meetings.store.create_meeting import create_meeting
from wisper.meetings.store.read_json import read_json
from wisper.shared.files.write_json import write_json


def import_meeting(source: Path, directory: Path, cancel, progress=lambda value: None) -> Path:
    source = source.resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in TEXT_FORMATS | MEDIA_FORMATS:
        raise ValueError("Choisir une transcription VTT, DOCX, SRT, TXT ou un fichier audio/vidéo pris en charge.")
    _check_cancel(cancel)
    directory.mkdir(parents=True, exist_ok=True)
    # Publish only a complete import; cancelled/failed staging cannot look like a full meeting.
    with tempfile.TemporaryDirectory(prefix=".import-", dir=directory) as staging:
        folder = create_meeting(Path(staging), source.stem)
        data = read_json(folder / "meeting.json")
        data.update(state="importing", imported_from=source.name, meeting_date=None)
        progress("Lecture de la transcription…" if source.suffix.lower() in TEXT_FORMATS else "Décodage audio local…")
        if source.suffix.lower() in TEXT_FORMATS:
            _transcript(source, data, cancel)
        else:
            _media(source, folder, data, cancel, progress)
        _check_cancel(cancel)
        write_json(folder / "meeting.json", data)
        destination = directory / folder.name
        folder.rename(destination)
    return destination
