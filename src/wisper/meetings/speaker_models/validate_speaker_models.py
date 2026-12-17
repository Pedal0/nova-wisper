from pathlib import Path
import hashlib

from wisper.meetings.speaker_models.constants import DIRECTORY, FILES


def validate_speaker_models(root: Path) -> Path:
    directory = root / DIRECTORY
    for name, expected in FILES.items():
        path = directory / name
        if not path.is_file():
            raise FileNotFoundError("Modèles de voix absents. Exécuter : python scripts/download_meeting_models.py")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError("Modèle de voix altéré : " + name)
    return directory
