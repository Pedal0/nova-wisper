"""Explicit downloads only: --model nano (default), 2.0, or parakeet."""
import argparse
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from wisper.engines.assets.cohere_dir import cohere_dir
from wisper.engines.assets.constants import COHERE_FILES, COHERE_MODELS
from wisper.engines.assets.validate_model import validate_model

URL = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
    "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2"
)
MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
ARCHIVE    = MODELS_DIR / "parakeet-v3.tar.bz2"
EXTRACTED  = MODELS_DIR / "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("nano", "2.0", "parakeet"), default="nano")
    args = parser.parse_args()
    MODELS_DIR.mkdir(exist_ok=True)
    try:
        if args.model == "parakeet":
            try:
                validate_model(EXTRACTED, "parakeet")
            except FileNotFoundError:
                print(f"Downloading from {URL} ...", flush=True)
                urllib.request.urlretrieve(URL, ARCHIVE)
                with tempfile.TemporaryDirectory(dir=MODELS_DIR) as staging:
                    with tarfile.open(ARCHIVE, "r:bz2") as tar:
                        tar.extractall(staging, filter="data")
                    extracted = Path(staging) / EXTRACTED.name
                    validate_model(extracted, "parakeet")
                    shutil.copytree(extracted, EXTRACTED, dirs_exist_ok=True)
                ARCHIVE.unlink(missing_ok=True)
            validate_model(EXTRACTED, "parakeet")
            destination = EXTRACTED
        else:
            from huggingface_hub import snapshot_download
            repo, revision = COHERE_MODELS[args.model]
            destination = MODELS_DIR.parent / cohere_dir(args.model)
            print(f"Downloading {repo} at {revision} -> {destination}", flush=True)
            snapshot_download(
                repo_id=repo, revision=revision, local_dir=destination,
                allow_patterns=[*COHERE_FILES, "README.md", "LICENSE*"], max_workers=2,
            )
            validate_model(destination, "cohere", args.model)
            from safetensors import safe_open
            with safe_open(destination / "model.safetensors", framework="numpy") as weights:
                if not list(weights.keys()):
                    raise ValueError("Downloaded checkpoint contains no tensors")
    except Exception as exc:
        print(f"Download failed: {exc}", file=sys.stderr)
        if isinstance(exc, ImportError):
            print("Install Cohere dependencies with: uv sync --extra cohere", file=sys.stderr)
        return 1
    print(f"Ready -> {destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
