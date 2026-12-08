from __future__ import annotations

import logging
import argparse
import multiprocessing as mp
import sys
import threading
from dataclasses import replace
from pathlib import Path

from wisper.audio_capture import AudioCapture
from wisper.config import Config, load_config, save_settings
from wisper.hotkey import HotkeyListener
from wisper.injector import TextInjector
from wisper.launcher import AppLauncher
from wisper.logging_setup import setup_logging
from wisper.model_assets import COHERE_MODELS, validate_model
from wisper.model_process import ModelProcess
from wisper.notes import NoteManager
from wisper.orchestrator import Orchestrator
from wisper.overlay import OverlayHUD
from wisper.ui_bridge import RunePill, RuneUI, find_ui_exe

logger = logging.getLogger(__name__)

# Tray "Model" entries: key -> label. Keys are "parakeet" or a Cohere variant.
MODELS = [("parakeet", "Parakeet (rapide, léger)")] + [(v, f"Cohere Transcribe {v}") for v in COHERE_MODELS]


def _model_config(cfg: Config, key: str) -> Config:
    if key == "parakeet":
        return replace(cfg, backend="parakeet")
    return replace(cfg, backend="cohere", cohere_model=key)


def _model_key(cfg: Config) -> str:
    return "parakeet" if cfg.backend == "parakeet" else cfg.cohere_model


def _root() -> Path:
    """Project root: exe directory (frozen) or working directory (dev)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path.cwd()


def main() -> int:
    # The frozen engine child re-runs this exe: let it branch off before anything else.
    mp.freeze_support()
    parser = argparse.ArgumentParser(description="Nova local dictation")
    parser.add_argument("--check-audio", type=Path, help="Transcribe a local 16 kHz mono PCM16 WAV and exit (no microphone)")
    args = parser.parse_args()
    cfg_path = _root() / "config.yaml"
    try:
        setup_logging(path=_root() / "nova.log")
        cfg = load_config(cfg_path) if cfg_path.exists() else Config()
        logging.getLogger().setLevel(cfg.log_level)
        logger.info("Loading %s (%s)...", _model_key(cfg), cfg.device)
        # The model lives in a child process: pausing ends it and returns all its RAM.
        transcriber = ModelProcess(cfg, _root())
        transcriber.load()
    except Exception as exc:
        logger.exception("Nova could not start")
        if getattr(sys, "frozen", False) and not args.check_audio:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, str(exc), "Nova - startup error", 0x10)
        return 1
    if args.check_audio:
        import wave
        import numpy as np
        try:
            with wave.open(str(args.check_audio), "rb") as wav:
                if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (16000, 1, 2):
                    raise ValueError("--check-audio needs a 16 kHz mono PCM16 WAV")
                samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
            logger.info("Audio check (%s): %s", transcriber.backend, transcriber.transcribe(samples))
            return 0
        except Exception:
            logger.exception("Audio check failed")
            return 1
        finally:
            transcriber.unload()
    audio = AudioCapture(sample_rate=16000)
    injector = TextInjector()

    tray = None  # set below; the UI sends tray clicks only after it has a menu

    def on_ui_event(event: dict) -> None:
        if event.get("e") == "tray" and tray is not None:
            tray.handle(event.get("id", ""))

    # One switch for the whole UI: the Rune process when it starts, else tkinter.
    ui = None
    ui_exe = find_ui_exe(_root())
    if ui_exe:
        ui = RuneUI(ui_exe, _root() / "nova-ui.log", on_event=on_ui_event, on_exit=lambda code: None)
        if not ui.start():
            logger.warning("nova-ui did not become ready; using the tkinter UI")
            ui.stop()
            ui = None
    overlay = RunePill(ui) if ui else OverlayHUD(width=cfg.overlay_width)

    # overlay.schedule() safely no-ops if the tk root isn't ready yet.
    # Actual UI calls only happen after overlay.create_window() (below), so the
    # ordering here is safe for both NoteManager and AppLauncher.
    notes = NoteManager(
        schedule_ui=overlay.schedule,
        data_path=_root() / "notes.json",
    )
    launcher = AppLauncher(
        schedule_ui=overlay.schedule,
        overlay=overlay,
        data_path=_root() / "launcher.json",
    )

    orch = Orchestrator(
        audio=audio,
        transcriber=transcriber,
        overlay=overlay,
        injector=injector,
        partial_interval_sec=cfg.partial_interval_sec,
        inject_min_chars=cfg.inject_min_chars,
        realtime_typing=cfg.realtime_typing,
        silence_sec=cfg.silence_sec,
        silence_threshold=cfg.silence_threshold,
        max_chunk_sec=cfg.max_chunk_sec,
        note_callback=notes.on_note,
        app_callback=launcher.handle,
        live_preview=cfg.live_preview,
    )

    listening = True
    paused = False
    # Serializes pause, resume, model switch and quit so only one engine is ever alive.
    engine_lock = threading.Lock()

    def guarded_press() -> None:
        # Never wait here: the key could be released before a model load finishes.
        if not engine_lock.acquire(blocking=False):
            overlay.flash("Chargement du modèle…", duration_ms=1500)
            return
        try:
            if listening and not paused:
                transcriber.resume()  # a failed decode disables the engine; it reloads on demand
                orch.on_press()
        finally:
            engine_lock.release()

    def guarded_release() -> None:
        orch.on_release()

    hotkey = HotkeyListener(cfg.hotkey, on_press=guarded_press, on_release=guarded_release)

    from wisper.rune_tray import RuneTray
    from wisper.tray import TrayApp

    def on_toggle(state: bool) -> None:
        nonlocal listening
        listening = state
        if not state:
            orch.cancel()
        logger.info("Listening %s", "enabled" if state else "disabled")

    def announce_ready() -> None:
        if transcriber.backend != transcriber.config.backend:
            overlay.flash("Repli Parakeet actif", duration_ms=4000)
        else:
            overlay.flash("Nova prête", duration_ms=1200)

    def on_pause_toggle(want_paused: bool) -> None:
        nonlocal paused
        with engine_lock:
            if want_paused:
                paused = True
                # Ending the engine first also interrupts a decode in progress.
                transcriber.unload()
                orch.cancel()
                logger.info("Nova paused — engine process stopped, memory freed.")
                overlay.flash("Nova en pause", duration_ms=1500)
            else:
                overlay.flash("Reprise de Nova…", duration_ms=1500)
                transcriber.load()
                paused = False
                logger.info("Nova resumed (%s).", transcriber.backend)
                announce_ready()

    def model_available(key: str) -> bool:
        target = _model_config(transcriber.config, key)
        try:
            validate_model(target.selected_model_dir(_root()), target.backend, target.cohere_model)
            return True
        except FileNotFoundError:
            return False

    def on_model(key: str) -> None:
        with engine_lock:
            new = _model_config(transcriber.config, key)
            if new == transcriber.config and (paused or transcriber.loaded):
                return
            save_settings(cfg_path, backend=new.backend, cohere_model=new.cohere_model)
            # Set the config before stopping the old engine so any reload uses the new model.
            transcriber.config, transcriber.backend = new, new.backend
            transcriber.unload()
            orch.cancel()
            logger.info("Model switched to %s (saved).", key)
            if paused:
                overlay.flash("Modèle enregistré : chargé à la reprise", duration_ms=2000)
                return
            overlay.flash("Chargement du modèle…", duration_ms=60000)
            try:
                transcriber.load()
            except Exception:
                overlay.flash("Échec du chargement du modèle (voir nova.log)", duration_ms=4000)
                raise
            announce_ready()

    def on_quit() -> None:
        nonlocal paused
        paused = True
        hotkey.stop()
        transcriber.unload()
        orch.cancel()
        overlay.close()

    # Startup toggle targets the packaged exe (frozen: itself; dev: dist build).
    exe = Path(sys.executable) if getattr(sys, "frozen", False) else _root() / "dist" / "Nova" / "Nova.exe"
    tray_args = dict(
        on_toggle=on_toggle,
        on_quit=on_quit,
        on_notes=notes.open_window,
        on_launcher=launcher.open_window,
        startup_cmd=f'"{exe}"' if exe.exists() else None,
        on_pause_toggle=on_pause_toggle,
        models=MODELS,
        current_model=lambda: _model_key(transcriber.config),
        model_available=model_available,
        on_model=on_model,
    )
    tray = RuneTray(ui=ui, **tray_args) if ui else TrayApp(**tray_args)
    overlay.create_window()

    def _start_background() -> None:
        hotkey.start()
        tray.run_detached()
        logger.info("Nova ready (%s). Hold '%s' to dictate.", transcriber.backend, cfg.hotkey)
        if transcriber.backend != cfg.backend:
            overlay.flash("Repli Parakeet actif", duration_ms=4000)

    threading.Thread(target=_start_background, daemon=True).start()
    if ui:
        ui.wait()  # returns on Quit, or if the UI process dies: Nova then shuts down cleanly
    else:
        overlay.start()
    hotkey.stop()
    transcriber.unload()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
