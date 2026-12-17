from pathlib import Path

from wisper.shared.files.user_data_dir import user_data_dir


def __init__(self, path: Path | None = None):
    self.path = path or user_data_dir() / "voices.json"
