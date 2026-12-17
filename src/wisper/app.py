from __future__ import annotations

import multiprocessing as mp

if __name__ == "__main__":
    mp.freeze_support()

import logging
import argparse
import os
import sys
import threading
from dataclasses import replace
from pathlib import Path

from wisper.dictation.audio_capture.audio_capture import AudioCapture
from wisper.config.config import Config
from wisper.config.load_config import load_config
from wisper.config.save_settings import save_settings
from wisper.dictation.hotkey.hotkey_listener import HotkeyListener
from wisper.dictation.text_injector import TextInjector
from wisper.launcher.app_launcher.app_launcher import AppLauncher
from wisper.shared.setup_logging import setup_logging
from wisper.engines.assets.constants import COHERE_MODELS
from wisper.engines.assets.validate_model import validate_model
from wisper.engines.model_process.model_process import ModelProcess
from wisper.notes.note_manager.note_manager import NoteManager
from wisper.dictation.orchestrator.orchestrator import Orchestrator
from wisper.ui.rune.find_ui_exe import find_ui_exe
from wisper.ui.rune.rune_pill import RunePill
from wisper.ui.rune.rune_ui.rune_ui import RuneUI
from wisper.ui.tk.overlay.overlay_hud.overlay_hud import OverlayHUD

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
    mp.freeze_support()
    parser = argparse.ArgumentParser(description="Nova local dictation")
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument("--check-audio", type=Path, help="Transcribe a local 16 kHz mono PCM16 WAV and exit (no microphone)")
    checks.add_argument("--check-meeting", type=Path, help="Process an existing local meeting folder and exit (no microphone)")
    args = parser.parse_args()
    cfg_path = _root() / "config.yaml"
    try:
        setup_logging(path=_root() / "nova.log")
        cfg = load_config(cfg_path) if cfg_path.exists() else Config()
        logging.getLogger().setLevel(cfg.log_level)
        logger.info("Dictation configured: %s/%s (%s)", cfg.backend, cfg.cohere_model, cfg.device)
        transcriber = ModelProcess(cfg, _root())
    except Exception as exc:
        logger.exception("Nova could not start")
        if getattr(sys, "frozen", False) and not args.check_audio and not args.check_meeting:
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
            text = transcriber.transcribe(samples)
            logger.info("Audio check (%s): %s", transcriber.backend, text)
            return 0
        except Exception:
            logger.exception("Audio check failed")
            return 1
        finally:
            transcriber.unload()
    # Only one owner may recover/write the user's meeting documents.
    from wisper.shared.acquire_instance import acquire_instance
    instance = acquire_instance()
    if instance is None:
        return 1 if args.check_meeting else 0
    if args.check_meeting:
        from wisper.meetings.store.read_meeting import read_meeting
        from wisper.meetings.worker.run_meeting import run_meeting
        context = mp.get_context("spawn")
        process = context.Process(target=run_meeting, args=(args.check_meeting.resolve(), _root(), cfg, context.Event()))
        process.start()
        process.join()
        state = read_meeting(args.check_meeting / "meeting.json")["state"]
        logger.info("Meeting check: %s", state)
        instance.close()
        return 0 if process.exitcode == 0 and state == "ready" else 1
    audio = AudioCapture(sample_rate=16000, device=cfg.microphone_device)
    injector = TextInjector()

    tray = None  # set below; the UI sends tray clicks only after it has a menu

    def on_ui_event(event: dict) -> None:
        kind = event.get("e")
        if kind == "tray" and tray is not None:
            tray.handle(event.get("id", ""))
        elif kind == "note.edit":
            notes.edit(event.get("id", ""), event.get("text", ""))
        elif kind == "note.delete":
            notes.delete(event.get("id", ""))
        elif kind == "app.add":
            schedule_tk(lambda: launcher.add_app(event.get("name", ""), event.get("path", ""), event.get("exe")))
        elif kind == "app.remove":
            schedule_tk(lambda: launcher.remove_app(event.get("name", "")))
        elif kind == "settings.open":
            settings.open_window(event.get("tab"))
        elif kind == "settings.save":
            def save_settings_now():
                settings.save(event.get("values", {}), event.get("api_key"), event.get("startup"), event.get("assistant_key"))
                tray.refresh()  # the startup switch also lives in the tray menu
            schedule_tk(save_settings_now)
        elif kind and kind.startswith("meeting."):
            schedule_tk(lambda: meetings_manager.handle(event))

    # The Rune process draws the pill and tray when it starts; without nova-ui.exe (build.py --tk) everything is tkinter.
    ui = tk_host = None
    ui_exe = find_ui_exe(_root())
    if ui_exe:
        ui = RuneUI(ui_exe, _root() / "nova-ui.log", on_event=on_ui_event, on_exit=lambda code: None)
        if ui.start():
            from wisper.ui.tk.tk_host.tk_host import TkHost
            tk_host = TkHost()  # the windows not drawn by Rune yet keep running on tkinter
        else:
            # A Rune build has no tkinter interface to fall back on: the tkinter build is a separate one.
            logger.error("nova-ui did not become ready; quitting")
            ui.stop()
            instance.close()
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, "L’interface de Nova n’a pas démarré sur ce PC.\n"
                                             "Utiliser le build tkinter : scripts/build.py --tk.", "Nova", 0x10)
            return 1
    overlay = RunePill(ui, cfg.overlay_width) if ui else OverlayHUD(width=cfg.overlay_width)
    schedule_tk = tk_host.schedule if tk_host else overlay.schedule

    # schedule_tk() safely no-ops if the tk root isn't ready yet.
    # Actual UI calls only happen after overlay.create_window() (below), so the
    # ordering here is safe for both NoteManager and AppLauncher.
    notes = NoteManager(
        schedule_ui=schedule_tk,
        data_path=_root() / "notes.json",
        publish=(lambda items, open_: ui.send("notes", items=items, open=open_)) if ui else None,
        notify=(lambda text: overlay.flash(text, duration_ms=6000)) if ui else None,
    )
    launcher = AppLauncher(
        schedule_ui=schedule_tk,
        overlay=overlay,
        data_path=_root() / "launcher.json",
        publish=(lambda state: ui.send("apps", **state)) if ui else None,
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
        error_callback=lambda error: overlay.flash("Dictée indisponible · vérifier Paramètres", duration_ms=5000),
    )

    listening = True
    paused = False
    meeting_active = False
    quitting = False
    resource_lock = threading.RLock()

    def guarded_press() -> None:
        # Never queue a press behind a model switch: its release may have already arrived.
        if not resource_lock.acquire(blocking=False):
            return
        try:
            if listening and not paused and not meeting_active and not quitting:
                transcriber.resume()
                orch.on_press()
        finally:
            resource_lock.release()

    def guarded_release() -> None:
        try:
            orch.on_release()
            if transcriber.backend != transcriber.config.backend:
                overlay.flash("Repli Parakeet actif", duration_ms=4000)
        except Exception:
            if not meeting_active and not paused and not quitting:
                overlay.flash("Dictée indisponible · vérifier Paramètres", duration_ms=5000)
            raise

    hotkey = HotkeyListener(cfg.hotkey, on_press=guarded_press, on_release=guarded_release)

    from wisper.ui.tk.tray_app.tray_app import TrayApp

    def on_toggle(state: bool) -> None:
        nonlocal listening
        with resource_lock:
            listening = state
            if not state:
                transcriber.unload()
                orch.cancel()
            elif not paused and not meeting_active and not quitting:
                transcriber.resume()
                transcriber.preload()
        logger.info("Listening %s", "enabled" if state else "disabled")

    def announce_ready() -> None:
        if transcriber.backend != transcriber.config.backend:
            overlay.flash("Repli Parakeet actif", duration_ms=4000)
        else:
            overlay.flash("Nova prête", duration_ms=1200)

    def on_pause_toggle(want_paused: bool) -> None:
        nonlocal paused
        with resource_lock:
            paused = want_paused
            if paused:
                transcriber.unload()
                orch.cancel()
            elif listening and not meeting_active and not quitting:
                transcriber.resume()
                transcriber.preload()
            overlay.flash("Nova en pause" if paused else "Nova prête", duration_ms=1500)

    def resources(acquire: bool) -> None:
        nonlocal meeting_active
        with resource_lock:
            if acquire and quitting:
                raise InterruptedError("Nova se ferme")
            meeting_active = acquire
            if acquire:
                transcriber.unload()
                orch.cancel()
            elif listening and not paused and not quitting:
                transcriber.resume()
                transcriber.preload()

    def apply_config(value):
        nonlocal cfg
        cfg = value
        logging.getLogger().setLevel(cfg.log_level)

    def model_available(key: str) -> bool:
        target = _model_config(cfg, key)
        try:
            validate_model(target.selected_model_dir(_root()), target.backend, target.cohere_model)
            return True
        except FileNotFoundError:
            return False

    def on_model(key: str) -> None:
        with resource_lock:
            if quitting:
                return
            new = _model_config(cfg, key)
            if new == transcriber.config and (paused or transcriber.loaded):
                return
            save_settings(cfg_path, backend=new.backend, cohere_model=new.cohere_model)
            apply_config(new)
            transcriber.config, transcriber.backend = new, new.backend
            transcriber.unload()
            orch.cancel()
            logger.info("Model switched to %s (saved).", key)
            if paused or not listening or meeting_active:
                overlay.flash("Modèle enregistré : chargé à la reprise", duration_ms=2000)
                return
            overlay.flash("Chargement du modèle…", duration_ms=60000)
            try:
                transcriber.load()
            except Exception:
                overlay.flash("Échec du chargement du modèle (voir nova.log)", duration_ms=4000)
                raise
            announce_ready()

    shutdown_done = threading.Event()

    def on_quit() -> None:
        def begin():
            nonlocal quitting
            if quitting:
                return
            meetings_manager.save_pending()
            settings.close()
            quitting = True
            def finish():
                try:
                    hotkey.stop()
                    transcriber.unload()
                    with resource_lock:
                        # A concurrent model switch may have been starting as quit interrupted it.
                        transcriber.unload()
                        orch.cancel()
                    meetings_manager.close()
                    tray.stop()
                    overlay.close()
                    shutdown_done.set()
                except Exception as exc:
                    logger.exception("Could not finalize Nova shutdown")
                    def failed(error=exc):
                        nonlocal quitting
                        quitting = False
                        text = f"Finalisation impossible : {error}. Réessayer Quitter après avoir vérifié le disque."
                        if ui:
                            overlay.flash(text, duration_ms=8000)
                            return
                        from tkinter import messagebox
                        messagebox.showerror("Fermeture de Nova", text, parent=tk_root)
                    schedule_tk(failed)
            threading.Thread(target=finish, daemon=False).start()
        schedule_tk(begin)

    # Startup toggle targets the packaged exe (frozen: itself; dev: dist build).
    exe = Path(sys.executable) if getattr(sys, "frozen", False) else _root() / "dist" / "Nova" / "Nova.exe"
    overlay.create_window()
    tk_root = tk_host.root if tk_host else overlay._root
    from wisper.meetings.manager.meeting_manager.meeting_manager import MeetingManager
    from wisper.settings.settings_window.settings_window import SettingsWindow
    meetings_manager = MeetingManager(schedule_tk, tk_root, _root(), lambda: cfg, resources,
                                     on_change=lambda: tray.refresh(),
                                     publish=(lambda state: ui.send("meetings", **state)) if ui else None)
    settings = SettingsWindow(schedule_tk, cfg_path, lambda: cfg, apply_config, _root(),
                              notes.open_window, launcher.open_window, f'"{exe}"' if exe.exists() else None,
                              publish=(lambda state: ui.send("settings", **state)) if ui else None,
                              launcher=launcher)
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
        on_settings=settings.open_window,
        on_meetings=meetings_manager.open_window,
        on_record=meetings_manager.toggle_recording,
        is_recording=lambda: meetings_manager.recording,
        is_meeting_busy=lambda: meetings_manager.busy,
    )
    from wisper.ui.rune.rune_tray.rune_tray import RuneTray
    tray = RuneTray(ui=ui, **tray_args) if ui else TrayApp(**tray_args)

    def _start_background() -> None:
        hotkey.start()
        tray.run_detached()
        transcriber.preload()
        logger.info("Nova ready (%s). Hold '%s' to dictate.", transcriber.backend, cfg.hotkey)
        if transcriber.backend != cfg.backend:
            overlay.flash("Repli Parakeet actif", duration_ms=4000)

    threading.Thread(target=_start_background, daemon=True).start()
    if not ui:
        overlay.start()
    else:
        ui.wait()  # returns on Quitter, or if the UI process dies
        if not quitting:
            logger.warning("nova-ui ended unexpectedly; shutting Nova down")
            on_quit()  # same path as Quitter: pending meeting edits are saved, the engine stops
        shutdown_done.wait(30)
    hotkey.stop()
    transcriber.unload()
    instance.close()
    if tk_host:
        tk_host.close()
        tk_host.join(5)
        logging.shutdown()
        # Tkinter widgets still referenced here would be freed by this thread, which makes Tcl panic.
        os._exit(0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
