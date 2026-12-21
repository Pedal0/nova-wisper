import logging

from wisper.dictation.audio_capture.audio_capture import AudioCapture
from wisper.dictation.text_injector import TextInjector
from wisper.ui.rune.find_ui_exe import find_ui_exe
from wisper.ui.rune.rune_pill import RunePill
from wisper.ui.rune.rune_ui.rune_ui import RuneUI
from wisper.ui.tk.overlay.overlay_hud.overlay_hud import OverlayHUD

logger = logging.getLogger(__name__)


def _build_ui(self) -> bool:
    self.audio = AudioCapture(sample_rate=16000, device=self.cfg.microphone_device)
    self.injector = TextInjector()

    # The Rune process draws the pill and tray when it starts; without nova-ui.exe (build.py --tk) everything is tkinter.
    self.ui = self.tk_host = None
    ui_exe = find_ui_exe(self.root)
    if ui_exe:
        self.ui = RuneUI(ui_exe, self.root / "nova-ui.log", on_event=self.on_ui_event, on_exit=lambda code: None)
        if self.ui.start():
            from wisper.ui.tk.tk_host.tk_host import TkHost
            self.tk_host = TkHost()  # the windows not drawn by Rune yet keep running on tkinter
        else:
            # A Rune build has no tkinter interface to fall back on: the tkinter build is a separate one.
            logger.error("nova-ui did not become ready; quitting")
            self.ui.stop()
            self.instance.close()
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, "L’interface de Nova n’a pas démarré sur ce PC.\n"
                                             "Utiliser le build tkinter : scripts/build.py --tk.", "Nova", 0x10)
            return False
    self.overlay = RunePill(self.ui, self.cfg.overlay_width) if self.ui else OverlayHUD(width=self.cfg.overlay_width)
    self.schedule_tk = self.tk_host.schedule if self.tk_host else self.overlay.schedule
    return True
