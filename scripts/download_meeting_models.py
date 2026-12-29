"""Explicit, SHA-256 pinned download of the local speaker models (about 420 MB). Files already there are kept."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import urllib.request

from wisper.meetings.speaker_models.constants import DIRECTORY, FILES
from wisper.meetings.speaker_models.validate_speaker_models import validate_speaker_models

DIARIZATION = "https://huggingface.co/nvidia/Nemotron-3-Diarization/resolve/52a432672732425e4c19765b9fec9b5810e6f4ba/"
ASSETS = {
    "config.json": DIARIZATION + "config.json",
    "processor_config.json": DIARIZATION + "processor_config.json",
    "model.safetensors": DIARIZATION + "model.safetensors",
    "embedding.onnx": "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_eres2net_sv_en_voxceleb_16k.onnx",
    # Both licences ask to travel with the models: OpenMDW-1.1 (diarization), Apache-2.0 (voice prints).
    "LICENSE-diarization": "https://raw.githubusercontent.com/OpenMDW/OpenMDW/b26b32b34ad2edcc29a7707abb68dcfb25a538c1/1.1/LICENSE.OpenMDW-1.1",
    "LICENSE-embedding": "https://raw.githubusercontent.com/modelscope/3D-Speaker/main/LICENSE",
}


def _intact(path: Path) -> bool:
    if not path.is_file() or path.name not in FILES:
        return path.is_file()
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == FILES[path.name]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, help="folder already holding some of the files, under their original names")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    destination = root / DIRECTORY
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        for name, url in ASSETS.items():
            if _intact(destination / name):
                continue
            path = Path(temporary) / name
            cached = args.cache_dir / url.rsplit("/", 1)[1] if args.cache_dir else None
            if cached and cached.exists():
                shutil.copy2(cached, path)
            else:
                print("Downloading", name, flush=True)
                urllib.request.urlretrieve(url, path)
            if not _intact(path):
                raise ValueError("SHA-256 mismatch: " + name)
            shutil.move(path, destination / name)
    validate_speaker_models(root)
    print("Ready:", destination)


if __name__ == "__main__":
    main()
