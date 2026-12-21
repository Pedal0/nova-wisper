from __future__ import annotations

from collections.abc import Callable

import pystray

from wisper.shared.windows_startup.startup_enabled import startup_enabled
from wisper.ui.tk.tray_app._make_icon import _make_icon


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
