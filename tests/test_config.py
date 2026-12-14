import textwrap
import pytest
from wisper.config import Config, load_config, save_settings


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
    assert cfg.partial_interval_sec == 0.7  # defaut
    assert cfg.device == "cuda"            # defaut: GPU, engines fall back to CPU
    assert (cfg.backend, cfg.cohere_model) == ("cohere", "nano")  # default
    assert cfg.fallback_to_parakeet is True
    assert cfg.language == cfg.meeting_language == "auto"


def test_legacy_forced_languages_migrate_to_automatic_detection(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text('language: fr\nmeeting_language: en\nmeeting_model: "2.0"\n', encoding="utf-8")
    cfg = load_config(path)
    assert cfg.language == cfg.meeting_language == "auto"
    assert cfg.meeting_model == "2.0"


def test_legacy_config_keeps_parakeet(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text('model_dir: "models/old"\n', encoding="utf-8")
    cfg = load_config(p)
    assert cfg.backend == "parakeet"
    assert cfg.selected_model_dir(tmp_path) == tmp_path / "models/old"


def test_legacy_owner_filter_is_ignored(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text('owner_voice_only: true\nbackend: cohere\n', encoding="utf-8")
    assert load_config(path) == Config(backend="cohere")


def test_variant_selects_correct_directory(tmp_path):
    assert Config(backend="cohere").selected_model_dir(tmp_path).name == "cohere-transcribe-2.0-nano"
    assert Config(backend="cohere", cohere_model="2.0").selected_model_dir(tmp_path).name == "cohere-transcribe-2.0"


def test_save_settings_keeps_comments_and_adds_missing_keys(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text('hotkey: "right ctrl"  # ptt\nbackend: parakeet   # "cohere" | "parakeet"\nlog_level: "INFO"', encoding="utf-8")
    save_settings(p, backend="cohere", cohere_model="2.0")
    text = p.read_text(encoding="utf-8")
    assert 'backend: "cohere"   # "cohere" | "parakeet"' in text
    assert 'hotkey: "right ctrl"  # ptt' in text
    cfg = load_config(p)
    assert (cfg.backend, cfg.cohere_model, cfg.log_level) == ("cohere", "2.0", "INFO")
    save_settings(tmp_path / "new.yaml", backend="parakeet")
    assert load_config(tmp_path / "new.yaml").backend == "parakeet"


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
