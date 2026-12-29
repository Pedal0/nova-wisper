"""Build Nova: download the missing models, compile exe, assemble dist/.

Usage:
  uv run --extra cohere --extra meetings --extra dev python scripts/build.py
  uv run --extra cohere --extra meetings --extra dev python scripts/build.py --debug
  uv run --extra cohere --extra meetings --extra dev python scripts/build.py --link-models
  uv run --extra cohere --extra meetings --extra dev python scripts/build.py --tk

--extra cohere-gpu instead of --extra cohere packs CUDA PyTorch: Cohere then runs on an NVIDIA GPU.
--tk builds the tkinter interface alone, without the Rune UI, in dist/NovaTk: for a PC where the
Rune UI does not run.

--link-models makes a build for this PC only: dist/<name>/models is a directory
junction to the project's models/ instead of a multi-GB copy.
"""
import os
import shutil
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import yaml

from wisper.config.load_config import load_config
from wisper.engines.assets.cohere_dir import cohere_dir
from wisper.engines.assets.constants import PARAKEET_DIR
from wisper.engines.assets.validate_model import validate_model
from wisper.meetings.speaker_models.validate_speaker_models import validate_speaker_models

ROOT      = Path(__file__).resolve().parents[1]
MODELS    = ROOT / "models"
DIST      = ROOT / "dist"
CONFIG    = ROOT / "config.yaml"
TK        = "--tk" in sys.argv


def _folder(debug: bool) -> Path:
    """dist/Nova, NovaDebug, NovaTk or NovaDebugTk: a tkinter build never replaces the Rune one."""
    return DIST / (("NovaDebug" if debug else "Nova") + ("Tk" if TK else ""))


def _voices_ready() -> bool:
    try:
        validate_speaker_models(ROOT)
        return True
    except (OSError, ValueError):
        return False


def _download_missing() -> None:
    """Fetch the least Nova needs: the configured speech model (Cohere Nano by default) and the meeting voices.

    A failed download does not stop here: _check_models refuses to build without the speech model, and without the
    voices meetings are still transcribed, so main only says so.
    """
    cfg = load_config(CONFIG)
    variant = "parakeet" if cfg.backend == "parakeet" else cfg.cohere_model
    standard = ROOT / (PARAKEET_DIR if variant == "parakeet" else cohere_dir(variant))
    commands = []
    try:
        validate_model(cfg.selected_model_dir(ROOT), cfg.backend, variant)
    except FileNotFoundError:
        if cfg.selected_model_dir(ROOT) == standard:  # a folder of the user's own is theirs to fill
            commands.append(["download_model.py", "--model", variant])
    if not _voices_ready():
        commands.append(["download_meeting_models.py"])
    for script, *options in commands:
        print(f"Missing models: running {' '.join([script, *options])}...", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / script), *options], cwd=ROOT)


def _check_models() -> bool:
    try:
        cfg = load_config(CONFIG)
        validate_model(cfg.selected_model_dir(ROOT), cfg.backend, cfg.cohere_model)
        if cfg.backend == "cohere":
            from transformers import CohereAsrV2ForConditionalGeneration, CohereAsrV2Processor
        import pyaudiowpatch
        import av
    except (OSError, ImportError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}")
        return False
    return True


def _compile(debug: bool) -> bool:
    import psutil
    executable = _folder(debug) / ("NovaDebug.exe" if debug else "Nova.exe")
    for process in psutil.process_iter(["exe"]):
        if process.info["exe"] and Path(process.info["exe"]).resolve() == executable.resolve():
            print("ERROR: Quit Nova before replacing its package.")
            return False
    # Debug builds use NovaDebug.spec (console=True); release use Nova.spec (console=False).
    # PyInstaller does not accept --console/--name alongside a .spec file.
    spec = ROOT / ("NovaDebug.spec" if debug else "Nova.spec")
    print(f"Compiling with PyInstaller ({'debug' if debug else 'release'})...")
    result = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm",
         "--distpath", str(ROOT / "build" / "package"), str(spec)],
        cwd=ROOT,
    )
    if result.returncode != 0:
        print("ERROR: PyInstaller failed.")
        return False
    name = "NovaDebug" if debug else "Nova"
    # Build in a staging folder so PyInstaller never deletes existing notes/models.
    internal = _folder(debug) / "_internal"
    if internal.exists():
        # Old DLLs and package metadata must not survive a runtime upgrade.
        shutil.rmtree(internal)
    shutil.copytree(ROOT / "build" / "package" / name, _folder(debug), dirs_exist_ok=True)
    return True


def _build_ui(debug: bool) -> bool:
    """nova-ui.exe (pill, tray, windows, in Rune) goes beside Nova.exe; ui/rust-toolchain.toml picks the compiler."""
    if shutil.which("cargo") is None:
        print("ERROR: cargo not found. Install Rust (https://rustup.rs) to build the Rune UI.")
        return False
    print("Compiling the Rune UI (cargo build --release)...")
    if subprocess.run(["cargo", "build", "--release", "--locked"], cwd=ROOT / "ui").returncode != 0:
        print("ERROR: cargo build failed.")
        return False
    shutil.copy2(ROOT / "ui" / "target" / "release" / "nova-ui.exe", _folder(debug) / "nova-ui.exe")
    return True


def _is_junction(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)())


def _remove_link(path: Path) -> None:
    """Remove the models link itself, never the models it points to."""
    if sys.platform == "win32":
        os.rmdir(path)  # junctions and directory symlinks
    else:
        path.unlink()  # rmdir refuses a symlink on POSIX (NotADirectoryError)


def _link_models(debug: bool) -> bool:
    """Point dist/<name>/models at the project's models/ (no copy, this PC only)."""
    dest = _folder(debug) / "models"
    if _is_junction(dest):
        _remove_link(dest)
    elif dest.exists():
        print(f"ERROR: {dest} holds copied models; delete it to link {MODELS} instead.")
        return False
    if sys.platform == "win32":
        # A junction needs neither administrator rights nor Developer Mode.
        result = subprocess.run(["cmd", "/c", "mklink", "/J", str(dest), str(MODELS)], capture_output=True, text=True)
        if result.returncode != 0:
            print(f"ERROR: could not link models: {result.stderr or result.stdout}")
            return False
    else:
        dest.symlink_to(MODELS, target_is_directory=True)
    print(f"Linked models: {dest} -> {MODELS}")
    return True


def _copy_models(debug: bool) -> None:
    cfg = load_config(CONFIG)
    dest = _folder(debug) / "models"
    if _is_junction(dest):
        _remove_link(dest)  # a previous --link-models build: copy for real, never into the source
    if MODELS.exists():
        print(f"Copying installed models -> {dest} ...")
        shutil.copytree(MODELS, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".cache", "*.incomplete", "*.tar.bz2"))
    # Also support model paths outside the project; make the built config portable.
    for source in (cfg.selected_model_dir(ROOT), ROOT / cfg.model_dir):
        if source.is_dir() and source.resolve().parent != MODELS.resolve():
            shutil.copytree(source, dest / source.name, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".cache"))


def _migrate_single_file_data(debug: bool) -> None:
    # The old single-file build kept user data next to dist/Nova.exe: copy it once.
    folder = _folder(debug)
    for name in ("notes.json", "launcher.json", "config.yaml"):
        if (DIST / name).is_file() and not (folder / name).exists():
            shutil.copy2(DIST / name, folder / name)
            print(f"Migrated {name} from the previous single-file build")


def _copy_config(debug: bool) -> None:
    cfg = load_config(CONFIG)
    data = asdict(cfg)
    data["model_dir"] = "models/" + Path(cfg.model_dir).name
    if cfg.backend == "cohere" and cfg.cohere_model_dir:
        data["cohere_model_dir"] = "models/" + cfg.selected_model_dir(ROOT).name
    dest = _folder(debug) / "config.yaml"
    if dest.exists():
        shutil.copy2(dest, dest.with_suffix(".yaml.bak"))
        # Keep the user's settings (e.g. the model picked in the tray); only add new keys.
        previous = yaml.safe_load(dest.read_text(encoding="utf-8"))
        if isinstance(previous, dict):
            if "model_dir" in previous and "backend" not in previous:
                previous["backend"] = "parakeet"
            data.update(previous)
    dest.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    print(f"Config written to {dest}")


def main() -> int:
    debug = "--debug" in sys.argv
    link = "--link-models" in sys.argv
    print(f"=== Build Nova {'[DEBUG]' if debug else ''}{'[TKINTER]' if TK else ''} ===\n")

    _download_missing()
    if not _check_models():
        return 1

    if not _compile(debug) or not (TK or _build_ui(debug)):
        return 1
    if TK:
        (_folder(debug) / "nova-ui.exe").unlink(missing_ok=True)  # Nova uses tkinter when nova-ui.exe is absent

    if link:
        if not _link_models(debug):
            return 1
    else:
        _copy_models(debug)
    _migrate_single_file_data(debug)
    _copy_config(debug)

    exe_name = "NovaDebug.exe" if debug else "Nova.exe"
    print(f"\nBuild complete!")
    folder = _folder(debug)
    print(f"  Executable : {folder / exe_name}")
    print(f"  UI         : " + ("tkinter" if TK else str(folder / "nova-ui.exe")))
    print(f"  Models     : {folder / 'models'}" + (f" -> {MODELS} (this PC only)" if link else ""))
    print(f"  Config     : {folder / 'config.yaml'}")
    if not _voices_ready():
        print("\nWARNING: the meeting voices could not be downloaded: meetings will not say who speaks.\n"
              "Run scripts/download_meeting_models.py, then build again.")
    if debug:
        print("\n  [DEBUG] A console window will open — errors will be visible.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
