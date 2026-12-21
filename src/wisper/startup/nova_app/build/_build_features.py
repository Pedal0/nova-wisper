from wisper.dictation.hotkey.hotkey_listener import HotkeyListener
from wisper.dictation.orchestrator.orchestrator import Orchestrator
from wisper.launcher.app_launcher.app_launcher import AppLauncher
from wisper.notes.note_manager.note_manager import NoteManager


def _build_features(self) -> None:
    # schedule_tk() safely no-ops if the tk root isn't ready yet.
    # Actual UI calls only happen after overlay.create_window() (in _build_windows), so the
    # ordering here is safe for both NoteManager and AppLauncher.
    self.notes = NoteManager(
        schedule_ui=self.schedule_tk,
        data_path=self.root / "notes.json",
        publish=(lambda items, open_: self.ui.send("notes", items=items, open=open_)) if self.ui else None,
        notify=(lambda text: self.overlay.flash(text, duration_ms=6000)) if self.ui else None,
    )
    self.launcher = AppLauncher(
        schedule_ui=self.schedule_tk,
        overlay=self.overlay,
        data_path=self.root / "launcher.json",
        publish=(lambda state: self.ui.send("apps", **state)) if self.ui else None,
    )

    self.orch = Orchestrator(
        audio=self.audio,
        transcriber=self.transcriber,
        overlay=self.overlay,
        injector=self.injector,
        partial_interval_sec=self.cfg.partial_interval_sec,
        inject_min_chars=self.cfg.inject_min_chars,
        realtime_typing=self.cfg.realtime_typing,
        silence_sec=self.cfg.silence_sec,
        silence_threshold=self.cfg.silence_threshold,
        max_chunk_sec=self.cfg.max_chunk_sec,
        note_callback=self.notes.on_note,
        app_callback=self.launcher.handle,
        live_preview=self.cfg.live_preview,
        error_callback=lambda error: self.overlay.flash("Dictée indisponible · vérifier Paramètres", duration_ms=5000),
    )

    self.hotkey = HotkeyListener(self.cfg.hotkey, on_press=self.guarded_press, on_release=self.guarded_release)
