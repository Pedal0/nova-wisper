from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys


def setup_logging(level: str = "INFO", path: Path | None = None) -> None:
    handlers = [logging.StreamHandler()] if sys.stderr is not None else []
    if path is not None:
        try:
            handler = RotatingFileHandler(path, maxBytes=2_000_000, backupCount=1, encoding="utf-8")
        except OSError:
            from wisper.shared.files.user_data_dir import user_data_dir
            directory = user_data_dir()
            directory.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(directory / path.name, maxBytes=2_000_000, backupCount=1, encoding="utf-8")
        handlers.append(handler)
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
    )
