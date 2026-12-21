import ast
import re
from pathlib import Path

import wisper

SRC = Path(wisper.__file__).parent
MIGRATED: list[str] = ["free_models.py", "api_key.py", "logging_setup.py", "instance.py", "html_clipboard.py", "config.py", "model_assets.py", "transcriber.py", "cohere_transcriber.py", "model_process.py", "orchestrator.py", "audio_capture.py", "hotkey.py", "injector.py", "notes.py", "launcher.py", "settings.py", "meetings.py", "meeting_store.py", "meeting_models.py", "meeting_capture.py", "meeting_import.py", "meeting_worker.py", "meeting_summary.py", "ui_bridge.py", "rune_tray.py", "tray.py", "tk_host.py", "windows_ui.py"]
PENDING: set[str] = set()
EXCEPTIONS: dict[str, str] = {
    "__init__.py": "keeps __version__ (out of scope)",
    "config/config.py": "dataclass fields and their __post_init__ validation stay together (spec exception)",
    "dictation/text_injector.py": "small class: every method ≤ 5 lines",
    "meetings/manager/stand_ins/_var.py": "small stand-in widget class",
    "meetings/manager/stand_ins/_tree.py": "small stand-in widget class",
    "meetings/manager/stand_ins/_text.py": "small stand-in widget class",
    "meetings/manager/stand_ins/_book.py": "small stand-in widget class",
    "meetings/manager/stand_ins/_button.py": "small stand-in widget class",
    "meetings/manager/stand_ins/_window.py": "small stand-in widget class",
    "ui/rune/rune_pill.py": "small class: every method ≤ 2 lines",
    "ui/tk/halo/_bitmap_header.py": "ctypes structure",
    "ui/tk/halo/_blend.py": "ctypes structure",
    "app.py": "entry point named by Nova.spec, NovaDebug.spec, pyproject and the dev command",
}


def expected_name(definition: str) -> str:
    """File stem for a definition name."""
    if definition == "__init__":
        return "init"
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", definition).lower()


def _rel(path: Path) -> str:
    return path.relative_to(SRC).as_posix()


def _checked() -> list[Path]:
    return [
        p for p in sorted(SRC.rglob("*.py"))
        if len(p.relative_to(SRC).parts) > 1
        and p.relative_to(SRC).parts[0] not in PENDING
        and "__pycache__" not in p.parts
        and _rel(p) not in EXCEPTIONS
    ]


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def test_expected_name():
    assert expected_name("OverlayHUD") == "overlay_hud"
    assert expected_name("_Tree") == "_tree"
    assert expected_name("CohereTranscriber") == "cohere_transcriber"
    assert expected_name("__init__") == "init"
    assert expected_name("_tick_partial") == "_tick_partial"


def test_migrated_modules_are_gone():
    for name in MIGRATED:
        assert not (SRC / name).exists(), f"{name} should be split into a folder"


def test_one_definition_per_file():
    defs = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    for path in _checked():
        found = [n.name for n in _parse(path).body if isinstance(n, defs)]
        assert len(found) <= 1, f"{_rel(path)} holds {len(found)} definitions: {found}"
        if found:
            assert path.stem == expected_name(found[0]), f"{_rel(path)} should be {expected_name(found[0])}.py"


def test_init_files_are_empty():
    inits = [p for p in _checked() if p.name == "__init__.py"]
    if "__init__.py" not in EXCEPTIONS:
        inits.append(SRC / "__init__.py")
    for path in inits:
        assert path.read_text(encoding="utf-8").strip() == "", f"{_rel(path)} must be empty"


def test_app_py_defines_no_function():
    tree = ast.parse((SRC / "app.py").read_text(encoding="utf-8"))
    assert [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))] == []


def test_top_level_holds_only_the_entry_point():
    assert {p.name for p in SRC.glob("*.py")} == {"__init__.py", "app.py"}


def test_methods_avoid_class_bound_features():
    for path in _checked():
        for node in ast.walk(_parse(path)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "super":
                assert node.args, f"{_rel(path)}: super() needs arguments"
            if isinstance(node, ast.Attribute):
                assert not (node.attr.startswith("__") and not node.attr.endswith("__")), (
                    f"{_rel(path)}: name-mangled attribute {node.attr}"
                )
