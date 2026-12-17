import importlib.util
from pathlib import Path

HOOKS = sorted((Path(__file__).resolve().parents[1] / "hooks").glob("hook-*.py"))


def test_every_pyinstaller_hook_names_an_importable_module():
    # A stale hook name silently drops Transformers from the frozen build.
    assert HOOKS
    for hook in HOOKS:
        module = hook.stem.removeprefix("hook-")
        assert importlib.util.find_spec(module) is not None, f"{hook.name}: {module} is not importable"
