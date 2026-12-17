from __future__ import annotations

from pathlib import Path


def meeting_variant(root: Path, wanted: str) -> tuple[str, str | None]:
    """The Transcribe variant to load and a warning when the wanted one is missing but another is installed."""
    from wisper.engines.assets.cohere_dir import cohere_dir
    from wisper.engines.assets.constants import COHERE_MODELS
    from wisper.engines.assets.validate_model import validate_model

    def installed(variant):
        try:
            validate_model(root / cohere_dir(variant), "cohere", variant)
            return True
        except FileNotFoundError:
            return False

    if installed(wanted):
        return wanted, None
    other = next((v for v in COHERE_MODELS if v != wanted and installed(v)), None)
    if other is None:
        return wanted, None  # the load error then names the missing download
    return other, f"Transcribe {wanted} non installé : Transcribe {other} utilisé."
