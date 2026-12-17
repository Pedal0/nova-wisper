from pathlib import Path


def local_audio(folder: Path, name: str) -> Path:
    path = (folder / name).resolve()
    if path.parent != folder.resolve() or path.suffix != ".wav":
        raise ValueError("Chemin audio invalide")
    return path
