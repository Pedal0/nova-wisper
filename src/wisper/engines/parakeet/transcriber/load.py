import logging

from wisper.engines.parakeet.sherpa_has_cuda import sherpa_has_cuda

logger = logging.getLogger(__name__)


def load(self) -> None:
    if self._recognizer is not None:
        return
    provider = "cuda" if self._device == "cuda" and sherpa_has_cuda() else "cpu"
    if self._device == "cuda" and provider == "cpu":
        logger.info("Parakeet runs on CPU: this sherpa-onnx build has no CUDA provider.")
    try:
        self._recognizer = self._build(self._dir, provider)
    except Exception:
        if provider == "cuda":
            logger.warning("CUDA provider unavailable, falling back to CPU.")
            self._recognizer = self._build(self._dir, "cpu")
        else:
            raise
