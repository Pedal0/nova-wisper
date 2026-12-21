import logging

from wisper.engines.assets.validate_model import validate_model
from wisper.engines.cohere._torchaudio_ready import _torchaudio_ready

logger = logging.getLogger(__name__)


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
        self._word_times = _torchaudio_ready()
        logger.info("Cohere %s loaded on %s (%s, %s), word times %s", self._variant, device, self._language or "auto",
                    self._mode, "on" if self._word_times else "off (torchaudio missing): dictation splits at pauses")
