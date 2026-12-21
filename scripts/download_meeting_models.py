"""Explicit, SHA-256 pinned download of local segmentation and speaker embeddings."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tarfile
import tempfile
import urllib.request

from wisper.meetings.speaker_models.constants import DIRECTORY
from wisper.meetings.speaker_models.validate_speaker_models import validate_speaker_models

ASSETS = (
    ("speaker-segmentation-models", "sherpa-onnx-pyannote-segmentation-3-0.tar.bz2", "24615ee884c897d9d2ba09bb4d30da6bb1b15e685065962db5b02e76e4996488"),
    ("speaker-recongition-models", "3dspeaker_speech_eres2net_sv_en_voxceleb_16k.onnx", "c4947caf150b8502fdd75bbe4089b971ab1ec42e90ee3ba547faca2cde44d9ee"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    destination = root / DIRECTORY
    destination.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary)
        for tag, name, expected in ASSETS:
            path = staging / name
            cached = args.cache_dir / name if args.cache_dir else None
            if cached and cached.exists():
                shutil.copy2(cached, path)
            else:
                print("Downloading", name, flush=True)
                urllib.request.urlretrieve("https://github.com/k2-fsa/sherpa-onnx/releases/download/" + tag + "/" + name, path)
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError("SHA-256 mismatch: " + name)
        with tarfile.open(staging / ASSETS[0][1]) as archive:
            for member, name in (("model.int8.onnx", "segmentation.onnx"), ("LICENSE", "LICENSE-segmentation")):
                (staging / name).write_bytes(archive.extractfile("sherpa-onnx-pyannote-segmentation-3-0/" + member).read())
        shutil.copy2(staging / ASSETS[1][1], staging / "embedding.onnx")
        # The upstream 3D-Speaker distribution is Apache-2.0.
        urllib.request.urlretrieve("https://raw.githubusercontent.com/modelscope/3D-Speaker/main/LICENSE", staging / "LICENSE-embedding")
        destination.mkdir(exist_ok=True)
        for name in ("segmentation.onnx", "embedding.onnx", "LICENSE-segmentation", "LICENSE-embedding"):
            shutil.copy2(staging / name, destination / name)
    validate_speaker_models(root)
    print("Ready:", destination)


if __name__ == "__main__":
    main()
