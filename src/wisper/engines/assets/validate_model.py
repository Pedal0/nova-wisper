from pathlib import Path

from wisper.engines.assets.constants import COHERE_FILES, PARAKEET_FILES


def validate_model(directory: Path, backend: str, variant: str = "nano") -> None:
    files = COHERE_FILES if backend == "cohere" else PARAKEET_FILES
    missing = [name for name in files if not (directory / name).is_file() or (directory / name).stat().st_size == 0]
    if missing:
        choice = variant if backend == "cohere" else "parakeet"
        raise FileNotFoundError(
            f"Model incomplete in {directory}: {', '.join(missing)}.\n"
            f"Run: uv run --extra cohere python scripts/download_model.py --model {choice}"
        )
