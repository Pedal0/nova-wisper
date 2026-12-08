from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import os
import re

import yaml

from wisper.model_assets import COHERE_MODELS, PARAKEET_DIR, cohere_dir


@dataclass(frozen=True)
class Config:
    hotkey: str = "right ctrl"
    partial_interval_sec: float = 0.7
    device: str = "cpu"
    model_dir: str = PARAKEET_DIR  # Parakeet path, also used for fallback
    backend: str = "parakeet"  # Cohere is opt-in: it needs `uv sync --extra cohere`
    cohere_model: str = "nano"
    cohere_model_dir: str = ""  # empty selects the standard path for the variant
    language: str = "fr"
    transcript_mode: str = "clean"
    num_threads: int = 4
    fallback_to_parakeet: bool = True
    live_preview: bool = True
    overlay_position: str = "bottom-center"
    overlay_width: int = 220
    inject_min_chars: int = 1
    realtime_typing: bool = True
    silence_sec: float = 0.6
    silence_threshold: float = 0.01
    max_chunk_sec: float = 12.0
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        for name, choices in {
            "backend": ("cohere", "parakeet"),
            "cohere_model": tuple(COHERE_MODELS),
            "device": ("cpu", "cuda"),
            "language": ("auto", "ar", "de", "el", "en", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt", "vi", "zh"),
            "transcript_mode": ("clean", "verbatim"),
        }.items():
            if getattr(self, name) not in choices:
                raise ValueError(f"{name} must be one of {choices}")
        if type(self.num_threads) is not int or self.num_threads < 1:
            raise ValueError("num_threads must be a positive integer")
        for name in ("partial_interval_sec", "silence_sec", "silence_threshold", "max_chunk_sec"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be a positive finite number")
        if self.max_chunk_sec <= self.silence_sec + 0.5:
            raise ValueError("max_chunk_sec must exceed silence_sec + 0.5")
        for name in ("fallback_to_parakeet", "live_preview", "realtime_typing"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(f"{name} must be true or false")

    def selected_model_dir(self, root: Path) -> Path:
        if self.backend == "parakeet":
            return root / self.model_dir
        return root / (self.cohere_model_dir or cohere_dir(self.cohere_model))


def load_config(path: str | Path) -> Config:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError("config.yaml must contain a mapping of settings")
    known = set(Config.__dataclass_fields__)
    filtered = {k: v for k, v in data.items() if k in known}
    return Config(**filtered)


def save_settings(path: str | Path, **values: str) -> None:
    """Rewrite only these top-level keys, keeping the user's comments and layout."""
    path = Path(path)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    for key, value in values.items():
        line = f'{key}: "{value}"'
        text, found = re.subn(rf'^{key}:[^\S\n]*("[^"\n]*"|\'[^\'\n]*\'|[^\s#]*)', lambda _: line, text, count=1, flags=re.M)
        if not found:
            text += ("\n" if text and not text.endswith("\n") else "") + line + "\n"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written config
