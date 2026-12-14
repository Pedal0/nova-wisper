from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)


def load_sherpa():
    # Preload only when inference needs it, ahead of Windows' older system DLL.
    import ctypes
    import importlib.util
    import sys
    if sys.platform == "win32":
        spec = importlib.util.find_spec("sherpa_onnx")
        dll = Path(spec.origin).parent / "lib" / "onnxruntime.dll" if spec and spec.origin else None
        if dll and dll.exists():
            ctypes.CDLL(str(dll))
    import sherpa_onnx
    return sherpa_onnx


def sherpa_has_cuda() -> bool:
    """True when the installed sherpa-onnx ships ONNX Runtime's CUDA provider.

    The PyPI wheel is CPU-only: asking it for "cuda" only prints a warning and
    runs on CPU, so the provider is requested only when the GPU build is present.
    """
    import importlib.util
    for name in ("sherpa_onnx", "sherpa_onnx_core"):
        spec = importlib.util.find_spec(name)
        if spec and spec.origin and (Path(spec.origin).parent / "lib" / "onnxruntime_providers_cuda.dll").exists():
            return True
    return False


class Transcriber:
    """Wraps sherpa-onnx + Parakeet-TDT.

    load()/unload() let the caller free the model's VRAM/RAM (~600MB on the
    default checkpoint) when Nova is paused, and rebuild it on resume without
    creating a new Transcriber.
    """

    backend = "parakeet"

    def __init__(self, model_dir: str, device: str = "cpu") -> None:
        self._dir = Path(model_dir)
        self._device = device
        self._recognizer: sherpa_onnx.OfflineRecognizer | None = None
        self.load()

    @property
    def loaded(self) -> bool:
        return self._recognizer is not None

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

    def unload(self) -> None:
        self._recognizer = None

    @staticmethod
    def _build(model_dir: Path, provider: str) -> sherpa_onnx.OfflineRecognizer:
        sherpa_onnx = load_sherpa()
        return sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(model_dir / "encoder.int8.onnx"),
            decoder=str(model_dir / "decoder.int8.onnx"),
            joiner=str(model_dir / "joiner.int8.onnx"),
            tokens=str(model_dir / "tokens.txt"),
            num_threads=2,
            model_type="nemo_transducer",
            decoding_method="greedy_search",
            provider=provider,
        )

    def _result(self, samples: np.ndarray, sample_rate: int):
        if self._recognizer is None:
            return None
        if samples.ndim > 1:
            samples = samples.reshape(-1)
        samples = np.ascontiguousarray(samples, dtype=np.float32)
        # Model requires at least ~0.5s of audio, otherwise shape {0,128} → RuntimeError
        if samples.size < sample_rate // 2:
            return None
        stream = self._recognizer.create_stream()
        stream.accept_waveform(sample_rate, samples)
        self._recognizer.decode_stream(stream)
        return stream.result

    def transcribe(self, samples: np.ndarray, sample_rate: int = 16000) -> str:
        """samples: float32 mono in [-1, 1]. Returns the text (may be empty)."""
        result = self._result(samples, sample_rate)
        return (result.text or "") if result else ""

    def transcribe_timed(self, samples: np.ndarray, sample_rate: int = 16000) -> list[tuple[str, float, float]]:
        """(token, start s, duration s) per token; a token starting with a space starts a word."""
        result = self._result(samples, sample_rate)
        return list(zip(result.tokens, result.timestamps, result.durations)) if result else []


def create_transcriber(cfg, root: Path):
    from wisper.model_assets import validate_model

    if cfg.backend == "cohere":
        try:
            from wisper.cohere_transcriber import CohereTranscriber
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
