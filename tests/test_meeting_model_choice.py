from wisper.meetings.worker.meeting_variant import meeting_variant
from wisper.engines.assets.cohere_dir import cohere_dir
from wisper.engines.assets.constants import COHERE_FILES


def install(root, variant):
    for name in COHERE_FILES:
        path = root / cohere_dir(variant) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")


def test_missing_meeting_model_falls_back_to_the_installed_one(tmp_path):
    install(tmp_path, "nano")
    assert meeting_variant(tmp_path, "2.0") == ("nano", "Transcribe 2.0 non installé : Transcribe nano utilisé.")


def test_installed_meeting_model_is_kept(tmp_path):
    install(tmp_path, "2.0")
    install(tmp_path, "nano")
    assert meeting_variant(tmp_path, "2.0") == ("2.0", None)


def test_without_any_model_the_choice_stays_so_the_error_names_it(tmp_path):
    assert meeting_variant(tmp_path, "2.0") == ("2.0", None)
