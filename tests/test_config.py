import textwrap
import pytest
from wisper.config import Config, load_config


def test_load_config_reads_values(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text(textwrap.dedent("""
        hotkey: "right ctrl"
        partial_interval_sec: 0.5
        device: "cpu"
        model_dir: "models/x"
        overlay_position: "bottom-center"
        overlay_width: 240
        inject_min_chars: 2
        realtime_typing: false
        silence_sec: 0.8
        log_level: "DEBUG"
    """), encoding="utf-8")
    cfg = load_config(p)
    assert isinstance(cfg, Config)
    assert cfg.hotkey == "right ctrl"
    assert cfg.partial_interval_sec == 0.5
    assert cfg.overlay_width == 240
    assert cfg.realtime_typing is False
    assert cfg.silence_sec == 0.8


def test_load_config_uses_defaults_for_missing_keys(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text('hotkey: "f9"\n', encoding="utf-8")
    cfg = load_config(p)
    assert cfg.hotkey == "f9"
    assert cfg.realtime_typing is True      # defaut
    assert cfg.partial_interval_sec == 2.0  # defaut
    assert cfg.device == "cpu"             # defaut


def test_legacy_config_keeps_parakeet(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text('model_dir: "models/old"\n', encoding="utf-8")
    cfg = load_config(p)
    assert cfg.backend == "parakeet"
    assert cfg.selected_model_dir(tmp_path) == tmp_path / "models/old"


def test_variant_selects_correct_directory(tmp_path):
    assert Config().selected_model_dir(tmp_path).name == "cohere-transcribe-2.0-nano"
    assert Config(cohere_model="2.0").selected_model_dir(tmp_path).name == "cohere-transcribe-2.0"


@pytest.mark.parametrize("values", [
    {"backend": "cloud"}, {"cohere_model": "typo"}, {"language": "unknown"},
    {"num_threads": 0}, {"partial_interval_sec": 0}, {"silence_sec": float("nan")},
    {"max_chunk_sec": 0.3}, {"fallback_to_parakeet": "false"},
    {"transcript_mode": "cleaned"},
])
def test_invalid_config_fails_before_loading_model(values):
    with pytest.raises(ValueError):
        Config(**values)


def test_config_rejects_yaml_list(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="mapping"):
        load_config(p)
