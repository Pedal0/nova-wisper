import os
from pathlib import Path


def user_data_dir() -> Path:
    return Path(os.environ.get("NOVA_DATA_DIR") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Nova")
