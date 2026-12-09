from __future__ import annotations

import logging
import threading
import winreg
from collections.abc import Callable

import pystray
from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = "Nova"


def startup_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
            winreg.QueryValueEx(key, _RUN_VALUE)
        return True
    except OSError:
        return False


def set_startup(cmd: str | None) -> None:
    """cmd = command line to run at logon; None removes the entry."""
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
    ) as key:
        if cmd:
            winreg.SetValueEx(key, _RUN_VALUE, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, _RUN_VALUE)
            except OSError:
                pass


def _make_icon(recording: bool = False) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((6, 6, 58, 58), fill=(220, 65, 65, 255) if recording else (80, 140, 255, 255))
    d.ellipse((22, 18, 42, 38), fill=(255, 255, 255, 210))
    return img


class TrayApp:
    """System tray icon: toggles listening, opens notes, quits the app."""

    def __init__(
        self,
        on_toggle: Callable[[bool], None],
        on_quit: Callable[[], None],
        on_notes: Callable[[], None] | None = None,
        on_launcher: Callable[[], None] | None = None,
        startup_cmd: str | None = None,
        on_pause_toggle: Callable[[bool], None] | None = None,
        models: list[tuple[str, str]] | None = None,
        current_model: Callable[[], str] | None = None,
        model_available: Callable[[str], bool] | None = None,
        on_model: Callable[[str], None] | None = None,
        on_settings=None,
        on_meetings=None,
        on_record=None,
        is_recording=lambda: False,
        is_meeting_busy=lambda: False,
    ) -> None:
        self._on_toggle = on_toggle
        self._on_quit = on_quit
        self._startup_cmd = startup_cmd
        self._on_pause_toggle = on_pause_toggle
        self._on_model = on_model
        self._listening = True
        self._paused = False
        self._pause_busy = False
        self._model_busy = False
        self._is_recording = is_recording

        menu_items: list[pystray.MenuItem] = [
            pystray.MenuItem(
                lambda item: "Dictée suspendue · réunion" if is_meeting_busy() else "Écoute : activée" if self._listening else "Écoute : désactivée",
                self._toggle,
            ),
        ]
        if on_model is not None and models and current_model and model_available:
            menu_items.append(pystray.MenuItem(
                lambda item: "Modèle (chargement…)" if self._model_busy else "Modèle",
                pystray.Menu(*(self._model_item(key, label, current_model, model_available) for key, label in models)),
            ))
        if on_settings:
            menu_items.append(pystray.MenuItem("Paramètres", on_settings))
        if on_record:
            menu_items.append(pystray.MenuItem(
                lambda item: "Arrêter l’enregistrement" if is_recording() else "Enregistrer une réunion",
                on_record, enabled=lambda item: is_recording() or not is_meeting_busy()))
        if on_meetings:
            menu_items.append(pystray.MenuItem("Réunions enregistrées", on_meetings))
        if on_notes is not None:
            menu_items.append(pystray.MenuItem("Notes", on_notes))
        if on_launcher is not None:
            menu_items.append(pystray.MenuItem("Applications", on_launcher))
        if on_pause_toggle is not None:
            menu_items.append(
                pystray.MenuItem(
                    lambda item: (
                        "Reprise…" if self._pause_busy and self._paused
                        else "Mise en pause…" if self._pause_busy
                        else "Reprendre" if self._paused
                        else "Mettre en pause (libère la mémoire)"
                    ),
                    self._toggle_pause,
                )
            )
        if startup_cmd is not None:
            menu_items.append(
                pystray.MenuItem(
                    "Démarrer avec Windows",
                    self._toggle_startup,
                    checked=lambda item: startup_enabled(),
                )
            )
        menu_items.append(pystray.MenuItem("Quitter", self._quit))

        self._icon = pystray.Icon(
            "nova",
            _make_icon(),
            "Nova voice dictation",
            menu=pystray.Menu(*menu_items),
        )

    def _toggle(self) -> None:
        self._listening = not self._listening
        self._on_toggle(self._listening)
        self._icon.update_menu()

    def _toggle_pause(self) -> None:
        if self._pause_busy or self._on_pause_toggle is None:
            return
        self._pause_busy = True
        self._icon.update_menu()
        target_paused = not self._paused

        def run() -> None:
            try:
                self._on_pause_toggle(target_paused)
                self._paused = target_paused
            except Exception:
                logger.exception("pause toggle failed")
            finally:
                self._pause_busy = False
                self._icon.update_menu()

        threading.Thread(target=run, daemon=True).start()

    def _model_item(self, key, label, current_model, model_available) -> pystray.MenuItem:
        return pystray.MenuItem(
            lambda item: label if model_available(key) else f"{label} (non installé)",
            lambda: self._choose_model(key),
            checked=lambda item: current_model() == key,
            enabled=lambda item: not self._model_busy and model_available(key),
            radio=True,
        )

    def _choose_model(self, key: str) -> None:
        if self._model_busy or self._on_model is None:
            return
        self._model_busy = True
        self._icon.update_menu()

        def run() -> None:
            try:
                self._on_model(key)
            except Exception:
                logger.exception("model switch failed")
            finally:
                self._model_busy = False
                self._icon.update_menu()

        # Loading a model takes seconds: keep the tray responsive.
        threading.Thread(target=run, daemon=True).start()

    def _toggle_startup(self) -> None:
        set_startup(None if startup_enabled() else self._startup_cmd)
        self._icon.update_menu()

    def _quit(self) -> None:
        self._on_quit()

    def stop(self) -> None:
        self._icon.stop()

    def run_detached(self) -> None:
        self._icon.run_detached()

    def refresh(self) -> None:
        recording = self._is_recording()
        self._icon.icon = _make_icon(recording)
        self._icon.title = "Nova — enregistrement en cours" if recording else "Nova voice dictation"
        self._icon.update_menu()
