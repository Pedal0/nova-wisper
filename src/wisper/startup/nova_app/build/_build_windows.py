import sys
from pathlib import Path

from wisper.startup._model_key import _model_key
from wisper.startup.constants import MODELS


def _build_windows(self) -> None:
    from wisper.ui.tk.tray_app.tray_app import TrayApp
    # Startup toggle targets the packaged exe (frozen: itself; dev: dist build).
    exe = Path(sys.executable) if getattr(sys, "frozen", False) else self.root / "dist" / "Nova" / "Nova.exe"
    self.overlay.create_window()
    self.tk_root = self.tk_host.root if self.tk_host else self.overlay._root
    from wisper.meetings.manager.meeting_manager.meeting_manager import MeetingManager
    from wisper.settings.settings_window.settings_window import SettingsWindow
    self.meetings_manager = MeetingManager(self.schedule_tk, self.tk_root, self.root, lambda: self.cfg, self.resources,
                                           on_change=lambda: self.tray.refresh(),
                                           publish=(lambda state: self.ui.send("meetings", **state)) if self.ui else None)
    self.settings = SettingsWindow(self.schedule_tk, self.cfg_path, lambda: self.cfg, self.apply_config, self.root,
                                   self.notes.open_window, self.launcher.open_window, f'"{exe}"' if exe.exists() else None,
                                   publish=(lambda state: self.ui.send("settings", **state)) if self.ui else None,
                                   launcher=self.launcher)
    tray_args = dict(
        on_toggle=self.on_toggle,
        on_quit=self.on_quit,
        on_notes=self.notes.open_window,
        on_launcher=self.launcher.open_window,
        startup_cmd=f'"{exe}"' if exe.exists() else None,
        on_pause_toggle=self.on_pause_toggle,
        models=MODELS,
        current_model=lambda: _model_key(self.transcriber.config),
        model_available=self.model_available,
        on_model=self.on_model,
        on_settings=self.settings.open_window,
        on_meetings=self.meetings_manager.open_window,
        on_record=self.meetings_manager.toggle_recording,
        is_recording=lambda: self.meetings_manager.recording,
        is_meeting_busy=lambda: self.meetings_manager.busy,
    )
    from wisper.ui.rune.rune_tray.rune_tray import RuneTray
    self.tray = RuneTray(ui=self.ui, **tray_args) if self.ui else TrayApp(**tray_args)
