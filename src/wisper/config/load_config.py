from __future__ import annotations

from pathlib import Path

import yaml

from wisper.config.config import Config


def load_config(path: str | Path) -> Config:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError("config.yaml must contain a mapping of settings")
    known = set(Config.__dataclass_fields__)
    filtered = {k: v for k, v in data.items() if k in known}
    # Configs written before the backend setting existed always dictated with Parakeet.
    if "model_dir" in filtered and "backend" not in filtered:
        filtered["backend"] = "parakeet"
    # Migrate previously forced languages: normal dictation/meetings now detect speech automatically.
    filtered.pop("language", None)
    filtered.pop("meeting_language", None)
    return Config(**filtered)
