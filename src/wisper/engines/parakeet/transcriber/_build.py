from __future__ import annotations

from pathlib import Path

from wisper.engines.parakeet.load_sherpa import load_sherpa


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
