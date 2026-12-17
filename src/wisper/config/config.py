from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math

from wisper.model_assets import COHERE_MODELS, PARAKEET_DIR, cohere_dir
from wisper.shared.http.check_api_url import check_api_url


@dataclass(frozen=True)
class Config:
    hotkey: str = "right ctrl"
    partial_interval_sec: float = 0.7
    device: str = "cuda"  # GPU by default; each engine falls back to CPU without one
    model_dir: str = PARAKEET_DIR  # Parakeet path, also used for fallback
    backend: str = "cohere"  # Nano by default; Parakeet is the fallback (fallback_to_parakeet)
    cohere_model: str = "nano"
    cohere_model_dir: str = ""  # empty selects the standard path for the variant
    language: str = "auto"
    transcript_mode: str = "clean"
    num_threads: int = 4
    fallback_to_parakeet: bool = True
    live_preview: bool = True
    overlay_width: int = 380
    inject_min_chars: int = 1
    realtime_typing: bool = True
    silence_sec: float = 0.6
    silence_threshold: float = 0.01
    max_chunk_sec: float = 12.0
    log_level: str = "INFO"
    microphone_device: str = ""
    meeting_microphone: str = ""
    meeting_output: str = ""
    meeting_directory: str = ""
    meeting_model: str = "2.0"
    meeting_language: str = "auto"
    summary_base_url: str = ""
    summary_model: str = ""
    summary_timeout: float = 120.0

    def __post_init__(self) -> None:
        for name, choices in {
            "backend": ("cohere", "parakeet"),
            "cohere_model": tuple(COHERE_MODELS),
            "meeting_model": tuple(COHERE_MODELS),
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
        for name in ("hotkey", "model_dir", "cohere_model_dir", "microphone_device", "meeting_microphone", "meeting_output",
                     "meeting_directory", "meeting_language", "summary_base_url", "summary_model", "log_level"):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f"{name} must be text")
        if self.meeting_language not in ("auto", "ar", "de", "el", "en", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt", "vi", "zh"):
            raise ValueError("Langue de réunion non prise en charge")
        if self.summary_base_url:
            check_api_url(self.summary_base_url)
        if isinstance(self.summary_timeout, bool) or not isinstance(self.summary_timeout, (int, float)) or not math.isfinite(self.summary_timeout) or not 10 <= self.summary_timeout <= 600:
            raise ValueError("Le délai API doit être supérieur ou égal à 10 secondes")
        if not self.hotkey.strip() or self.log_level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            raise ValueError("Raccourci ou niveau de journal invalide")
        for name, minimum in (("overlay_width", 160), ("inject_min_chars", 1)):
            if type(getattr(self, name)) is not int or getattr(self, name) < minimum:
                raise ValueError(f"{name} doit être un entier ≥ {minimum}")

    def selected_model_dir(self, root: Path) -> Path:
        if self.backend == "parakeet":
            return root / self.model_dir
        return root / (self.cohere_model_dir or cohere_dir(self.cohere_model))
