from __future__ import annotations

import gc
import logging
import threading
from pathlib import Path

import numpy as np

from wisper.model_assets import validate_model

logger = logging.getLogger(__name__)


class CohereTranscriber:
    """Transcribe 2 / Nano, using only local weights and native Transformers code."""

    backend = "cohere"

    def __init__(self, model_dir: str, *, device: str = "cpu", language: str = "auto",
                 transcript_mode: str = "clean", num_threads: int = 4, variant: str = "nano") -> None:
        self._dir = Path(model_dir)
        self._device = device
        self._language = None if language == "auto" else language
        self._mode = transcript_mode
        self._threads = num_threads
        self._variant = variant
        self._lock = threading.RLock()
        self._model = self._processor = None
        self.load()

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        with self._lock:
            if self.loaded:
                return
            validate_model(self._dir, "cohere", self._variant)
            try:
                import torch
                from transformers import CohereAsrV2ForConditionalGeneration, CohereAsrV2Processor
            except ImportError as exc:
                raise RuntimeError("Cohere runtime missing. Run: uv sync --extra cohere (see README).") from exc
            torch.set_num_threads(self._threads)
            device = self._device
            if device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA unavailable; using CPU for Cohere.")
                device = "cpu"
            # Most CPUs emulate BF16 slowly: use FP32 unless a BF16-capable GPU runs it.
            dtype = torch.bfloat16 if device == "cuda" and torch.cuda.is_bf16_supported() else torch.float32
            processor = CohereAsrV2Processor.from_pretrained(str(self._dir), local_files_only=True)
            model = CohereAsrV2ForConditionalGeneration.from_pretrained(
                str(self._dir), local_files_only=True, dtype=dtype,
                # Transformers otherwise enables downloadable Hub kernels by default.
                use_kernels=False, attn_implementation="sdpa",
            ).to(device).eval()
            self._processor, self._model = processor, model
            logger.info("Cohere %s loaded on %s (%s, %s)", self._variant, device, self._language or "auto", self._mode)

    def unload(self) -> None:
        with self._lock:
            self._model = self._processor = None
            gc.collect()
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    def transcribe(self, samples: np.ndarray, sample_rate: int = 16000) -> str:
        with self._lock:
            if not self.loaded or samples.size < sample_rate // 2:
                return ""
            if sample_rate != 16000:
                raise ValueError("Cohere expects 16000 Hz mono audio; resample before transcription.")
            if samples.ndim != 1 or not np.isfinite(samples).all():
                raise ValueError("Audio must be a finite mono waveform.")
            if not np.any(samples):
                return ""
            import torch
            with torch.inference_mode():
                inputs = self._processor.apply_transcription_request(
                    np.ascontiguousarray(samples, dtype=np.float32),
                    language=self._language, transcript_mode=self._mode,
                ).to(self._model.device, dtype=self._model.dtype)
                outputs = self._model.generate(**inputs)
                return self._processor.decode(
                    outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"],
                )[0].strip()
