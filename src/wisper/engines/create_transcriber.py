import logging
from pathlib import Path

from wisper.engines.parakeet.transcriber.transcriber import Transcriber

logger = logging.getLogger(__name__)


def create_transcriber(cfg, root: Path):
    from wisper.engines.assets.validate_model import validate_model

    if cfg.backend == "cohere":
        try:
            from wisper.engines.cohere.cohere_transcriber.cohere_transcriber import CohereTranscriber
            return CohereTranscriber(
                str(cfg.selected_model_dir(root)), device=cfg.device, language=cfg.language,
                transcript_mode=cfg.transcript_mode, num_threads=cfg.num_threads, variant=cfg.cohere_model,
            )
        except Exception as exc:
            if not cfg.fallback_to_parakeet:
                raise
            logger.warning("Cohere could not load: %s\nFalling back to local Parakeet.", exc)
            try:
                validate_model(root / cfg.model_dir, "parakeet")
            except FileNotFoundError as fallback_error:
                raise RuntimeError(f"Cohere failed: {exc}\nParakeet fallback unavailable: {fallback_error}") from exc
    validate_model(root / cfg.model_dir, "parakeet")
    return Transcriber(str(root / cfg.model_dir), device=cfg.device)
