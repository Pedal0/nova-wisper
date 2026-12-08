"""Pinned ONNX assets used by the local meeting speaker pipeline."""
from pathlib import Path
import hashlib

DIRECTORY = "models/meeting-speakers"
EMBEDDING_MODEL = "eres2net-voxceleb-c4947caf"
FILES = {
    "segmentation.onnx": "d582f4b4c6b48205de7e0643c57df0df5615a3c176189be3fc461e9d18827b5d",
    "embedding.onnx": "c4947caf150b8502fdd75bbe4089b971ab1ec42e90ee3ba547faca2cde44d9ee",
}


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
