from types import SimpleNamespace
from unittest.mock import MagicMock
import sys

import numpy as np
import pytest

from wisper.engines.cohere.cohere_transcriber.cohere_transcriber import CohereTranscriber
from wisper.config.config import Config
from wisper.engines.assets.constants import COHERE_FILES, PARAKEET_FILES
from wisper.engines.assets.validate_model import validate_model
from wisper.engines.create_transcriber import create_transcriber


def model_files(path, names):
    for name in names:
        p = path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"fixture")


def test_missing_checkpoint_gives_explicit_download_command(tmp_path):
    with pytest.raises(FileNotFoundError, match="download_model.py --model nano"):
        CohereTranscriber(str(tmp_path))


def test_empty_weight_is_not_a_valid_model(tmp_path):
    model_files(tmp_path, COHERE_FILES)
    (tmp_path / "model.safetensors").write_bytes(b"")
    with pytest.raises(FileNotFoundError, match="model.safetensors"):
        validate_model(tmp_path, "cohere")


@pytest.mark.parametrize("device,cuda,bf16,expected_device,expected_dtype", [
    ("cpu", False, False, "cpu", "float32"),
    ("cuda", False, False, "cpu", "float32"),
    ("cuda", True, True, "cuda", "bfloat16"),
    ("cuda", True, False, "cuda", "float32"),
])
@pytest.mark.parametrize("language, spoken, expected_language", [("fr", "Bonjour.", "fr"), ("en", "Hello.", "en"),
                                                               ("auto", "Hello, bonjour.", None)])
def test_local_inference_language_and_reload(
    tmp_path, monkeypatch, device, cuda, bf16, expected_device, expected_dtype, language, spoken, expected_language,
):
    model_files(tmp_path, COHERE_FILES)
    torch = MagicMock()
    torch.cuda.is_available.return_value = cuda
    torch.cuda.is_bf16_supported.return_value = bf16
    monkeypatch.setitem(sys.modules, "torch", torch)
    model = MagicMock(device="cpu", dtype="fp32")
    model.to.return_value = model
    model.eval.return_value = model
    processor = MagicMock()
    inputs = {"input_features": object(), "audio_chunk_index": [(0, None)]}
    processor.apply_transcription_request.return_value.to.return_value = inputs
    processor.decode.return_value = [" " + spoken + " "]
    Model = MagicMock()
    Model.from_pretrained.return_value = model
    Processor = MagicMock()
    Processor.from_pretrained.return_value = processor
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(
        CohereAsrV2ForConditionalGeneration=Model, CohereAsrV2Processor=Processor))

    t = create_transcriber(Config(backend="cohere", cohere_model_dir=str(tmp_path), device=device,
                                 language=language, fallback_to_parakeet=False), tmp_path)
    assert Model.from_pretrained.call_args.kwargs["local_files_only"] is True
    assert Model.from_pretrained.call_args.kwargs["use_kernels"] is False
    assert Model.from_pretrained.call_args.kwargs["attn_implementation"] == "sdpa"
    assert Model.from_pretrained.call_args.kwargs["dtype"] == getattr(torch, expected_dtype)
    model.to.assert_called_once_with(expected_device)
    assert Processor.from_pretrained.call_args.kwargs["local_files_only"] is True
    assert t.transcribe(np.ones(16000, dtype=np.float32)) == spoken
    assert processor.apply_transcription_request.call_args.kwargs == dict(language=expected_language, transcript_mode="clean")
    assert processor.decode.call_args.kwargs["audio_chunk_index"] == [(0, None)]
    t.load()
    assert Model.from_pretrained.call_count == 1
    with pytest.raises(ValueError, match="16000"):
        t.transcribe(np.ones(44100), 44100)
    for samples in (np.ones((16000, 2)), np.full(16000, np.nan)):
        with pytest.raises(ValueError, match="mono"):
            t.transcribe(samples)
    for samples in (np.ones(0), np.ones(100), np.zeros(16000)):
        assert t.transcribe(samples) == ""
    assert model.generate.call_count == 1
    t.unload()
    assert not t.loaded
    assert t.transcribe(np.ones(16000)) == ""
    t.load()
    assert t.loaded
    assert Model.from_pretrained.call_count == 2


def test_fallback_is_local_and_can_be_disabled(tmp_path, monkeypatch, caplog):
    model_files(tmp_path / Config().model_dir, PARAKEET_FILES)
    fake = MagicMock()
    monkeypatch.setattr("wisper.engines.create_transcriber.Transcriber", fake)
    create_transcriber(Config(backend="cohere"), tmp_path)
    assert fake.call_count == 1
    assert "Falling back to local Parakeet" in caplog.text
    with pytest.raises(FileNotFoundError):
        create_transcriber(Config(backend="cohere", fallback_to_parakeet=False), tmp_path)
    assert fake.call_count == 1


def test_checkpoint_decoder_error_uses_fallback(tmp_path, monkeypatch):
    class CheckpointError(Exception):
        pass

    model_files(tmp_path / Config().model_dir, PARAKEET_FILES)
    cohere = MagicMock(side_effect=CheckpointError("corrupt checkpoint"))
    parakeet = MagicMock()
    monkeypatch.setattr("wisper.engines.cohere.cohere_transcriber.cohere_transcriber.CohereTranscriber", cohere)
    monkeypatch.setattr("wisper.engines.create_transcriber.Transcriber", parakeet)
    assert create_transcriber(Config(backend="cohere"), tmp_path) is parakeet.return_value
    with pytest.raises(CheckpointError, match="corrupt checkpoint"):
        create_transcriber(Config(backend="cohere", fallback_to_parakeet=False), tmp_path)


def test_timed_words_glue_untimed_punctuation_and_refuse_untimed_words():
    from wisper.engines.cohere._words import _words
    chunks = [{"text": "avant", "timestamp": (8.6, 8.9)}, {"text": "vendredi", "timestamp": (8.9, 9.5)},
              {"text": "J'ai", "timestamp": (10.4, 10.6)}]
    words = _words("avant vendredi ? J'ai", chunks)
    assert [w for w, *_ in words] == [" avant", " vendredi ?", " J'ai"]  # the French "?" is never timed
    assert [round(t, 2) for _, t, _ in words] == [8.6, 8.9, 10.4]
    assert _words("avant vendredi ? J'ai trois", chunks) is None  # "trois" untimed: split at pauses instead


def test_no_word_times_without_torchaudio():
    t = CohereTranscriber.__new__(CohereTranscriber)
    t._word_times = False  # what load() finds when torchaudio does not import
    assert t.transcribe_timed(np.ones(16000, dtype=np.float32)) is None  # dictation splits at pauses instead


def test_failed_word_alignment_falls_back_instead_of_cancelling(monkeypatch):
    import threading
    torch = MagicMock()
    monkeypatch.setitem(sys.modules, "torch", torch)
    t = CohereTranscriber.__new__(CohereTranscriber)
    t._lock, t._word_times, t._language, t._mode = threading.RLock(), True, None, "clean"
    t._model, t._processor = MagicMock(), MagicMock()
    t._processor.align_word_timestamps.side_effect = RuntimeError("alignment")
    assert t.transcribe_timed(np.ones(16000, dtype=np.float32)) is None
