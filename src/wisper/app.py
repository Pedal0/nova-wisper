from __future__ import annotations

import logging
import argparse
import sys
import threading
from pathlib import Path

from wisper.audio_capture import AudioCapture
from wisper.config import Config, load_config
from wisper.hotkey import HotkeyListener
from wisper.injector import TextInjector
from wisper.launcher import AppLauncher
from wisper.logging_setup import setup_logging
from wisper.notes import NoteManager
from wisper.orchestrator import Orchestrator
from wisper.overlay import OverlayHUD
from wisper.transcriber import create_transcriber

logger = logging.getLogger(__name__)


def _root() -> Path:
    """Project root: exe directory (frozen) or working directory (dev)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path.cwd()


def main() -> int:
    parser = argparse.ArgumentParser(description="Nova local dictation")
    parser.add_argument("--check-audio", type=Path, help="Transcribe a local 16 kHz mono PCM16 WAV and exit (no microphone)")
    args = parser.parse_args()
    cfg_path = _root() / "config.yaml"
    setup_logging(path=_root() / "nova.log")
    try:
        cfg = load_config(cfg_path) if cfg_path.exists() else Config()
        logging.getLogger().setLevel(cfg.log_level)
        logger.info("Loading %s/%s (%s)...", cfg.backend, cfg.cohere_model, cfg.device)
        transcriber = create_transcriber(cfg, _root())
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
    overlay = OverlayHUD(width=cfg.overlay_width)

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

    def guarded_press() -> None:
        if listening and not paused:
            orch.on_press()

    def guarded_release() -> None:
        orch.on_release()

    hotkey = HotkeyListener(cfg.hotkey, on_press=guarded_press, on_release=guarded_release)

    from wisper.tray import TrayApp

    def on_toggle(state: bool) -> None:
        nonlocal listening
        listening = state
        if not state:
            orch.cancel()
        logger.info("Listening %s", "enabled" if state else "disabled")

    def on_pause_toggle(want_paused: bool) -> None:
        nonlocal paused
        if want_paused:
            paused = True
            orch.cancel()
            transcriber.unload()
            logger.info("Nova paused — model unloaded.")
            overlay.flash("Nova paused", duration_ms=1500)
        else:
            overlay.flash("Nova resuming...", duration_ms=1500)
            transcriber.load()
            paused = False
            logger.info("Nova resumed — model reloaded.")
            overlay.flash("Nova ready", duration_ms=1200)

    def on_quit() -> None:
        nonlocal paused
        paused = True
        hotkey.stop()
        orch.cancel()
        overlay.close()

    # Startup toggle targets the packaged exe (frozen: itself; dev: dist build).
    exe = Path(sys.executable) if getattr(sys, "frozen", False) else _root() / "dist" / "Nova" / "Nova.exe"
    tray = TrayApp(
        on_toggle=on_toggle,
        on_quit=on_quit,
        on_notes=notes.open_window,
        on_launcher=launcher.open_window,
        startup_cmd=f'"{exe}"' if exe.exists() else None,
        on_pause_toggle=on_pause_toggle,
    )
    overlay.create_window()

    def _start_background() -> None:
        hotkey.start()
        tray.run_detached()
        logger.info("Nova ready (%s). Hold '%s' to dictate.", transcriber.backend, cfg.hotkey)
        if transcriber.backend != cfg.backend:
            overlay.flash("Parakeet fallback active", duration_ms=4000)

    threading.Thread(target=_start_background, daemon=True).start()
    overlay.start()
    hotkey.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
