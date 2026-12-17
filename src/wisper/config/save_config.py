from __future__ import annotations

from pathlib import Path
import os

import yaml

from wisper.config.config import Config


def save_config(path: Path, config: Config) -> None:
    from dataclasses import asdict
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(data, dict):
        data = {}
    data.update(asdict(config))
    temporary = path.with_suffix(".yaml.tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        yaml.safe_dump(data, stream, sort_keys=False, allow_unicode=True)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
