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
        self._word_times = False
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
            self._word_times = _torchaudio_ready()
            logger.info("Cohere %s loaded on %s (%s, %s), word times %s", self._variant, device, self._language or "auto",
                        self._mode, "on" if self._word_times else "off (torchaudio missing): dictation splits at pauses")

    def unload(self) -> None:
        with self._lock:
            self._model = self._processor = None
            gc.collect()
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    def transcribe(self, samples: np.ndarray, sample_rate: int = 16000) -> str:
        return self._run(samples, sample_rate, timed=False)

    def transcribe_timed(self, samples: np.ndarray, sample_rate: int = 16000) -> list[tuple[str, float, float]] | None:
        """(" word", start s, duration s) per word, as the Parakeet transcriber gives its tokens.

        None when words cannot be timed (no torchaudio, alignment failure): dictation then splits at pauses.
        """
        if not self._word_times:
            return None
        return self._run(samples, sample_rate, timed=True)

    def _run(self, samples: np.ndarray, sample_rate: int, timed: bool):
        with self._lock:
            if not self.loaded or samples.size < sample_rate // 2:
                return [] if timed else ""
            if sample_rate != 16000:
                raise ValueError("Cohere expects 16000 Hz mono audio; resample before transcription.")
            if samples.ndim != 1 or not np.isfinite(samples).all():
                raise ValueError("Audio must be a finite mono waveform.")
            if not np.any(samples):
                return [] if timed else ""
            import torch
            with torch.inference_mode():
                inputs = self._processor.apply_transcription_request(
                    np.ascontiguousarray(samples, dtype=np.float32),
                    language=self._language, transcript_mode=self._mode,
                ).to(self._model.device, dtype=self._model.dtype)
                if not timed:
                    outputs = self._model.generate(**inputs)
                    return self._processor.decode(
                        outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"],
                    )[0].strip()
                # Word times come from the same encoder pass (needs torchaudio for the CTC alignment).
                try:
                    outputs = self._model.generate(**inputs, return_alignment_logits=True)
                    aligned = self._processor.align_word_timestamps(
                        self._processor.decode(outputs.sequences, skip_special_tokens=True), outputs.alignment_logits,
                        inputs["attention_mask"], language=self._language, audio_chunk_index=inputs["audio_chunk_index"],
                    )[0]
                except Exception:
                    # A failed alignment (or a variant without it) must not cancel the work: callers fall back.
                    logger.exception("Cohere word alignment failed; falling back to plain text")
                    self._word_times = False  # one failure, not a double decode and a traceback per segment
                    return None
            return _words(aligned["text"], aligned["chunks"])


def _torchaudio_ready() -> bool:
    try:
        from torchaudio.functional import forced_align  # noqa: F401  (Cohere word alignment)
        return True
    except Exception:  # missing, or its DLLs do not load in this bundle
        return False


def _words(text: str, chunks: list[dict]) -> list[tuple[str, float, float]] | None:
    """Timed words, with the untimed punctuation-only ones (French " ?") glued to the word before.

    None if a real word went untimed (Chinese and Japanese are timed per token): split at pauses instead.
    """
    words, timed = [], iter(chunks)
    for word in text.split():
        if any(c.isalnum() for c in word):
            chunk = next(timed, None)
            if chunk is None or chunk["text"] != word:
                return None
            start, end = chunk["timestamp"]
            words.append((" " + word, start, end - start))
        elif words:
            words[-1] = (words[-1][0] + " " + word,) + words[-1][1:]
    return words
