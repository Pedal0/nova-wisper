from __future__ import annotations

from wisper.launcher.app_launcher.init import __init__
from wisper.launcher.app_launcher.storage._llm import _llm
from wisper.launcher.app_launcher.storage._apps import _apps
from wisper.launcher.app_launcher.storage._load import _load
from wisper.launcher.app_launcher.storage._save import _save
from wisper.launcher.app_launcher.api.handle import handle
from wisper.launcher.app_launcher.api.open_window import open_window
from wisper.launcher.app_launcher.api.public_state import public_state
from wisper.launcher.app_launcher.api.add_app import add_app
from wisper.launcher.app_launcher.api.remove_app import remove_app
from wisper.launcher.app_launcher.api.save_llm import save_llm
from wisper.launcher.app_launcher.api._show import _show
from wisper.launcher.app_launcher.api._run import _run
from wisper.launcher.app_launcher.window._open_window import _open_window
from wisper.launcher.app_launcher.window._build_window import _build_window
from wisper.launcher.app_launcher.window._build_llm_section import _build_llm_section
from wisper.launcher.app_launcher.window._build_apps_section import _build_apps_section
from wisper.launcher.app_launcher.window._refresh_app_list import _refresh_app_list
from wisper.launcher.app_launcher.window._remove_app import _remove_app


class AppLauncher:
    """
    Voice-triggered app opener/closer + management UI.

    Data stored in launcher.json (next to Nova.exe or at project root in dev):
        {
          "llm": {"base_url": "...", "api_key": "...", "model": "..."},
          "apps": [{"name": "Discord", "path": "C:/..."}, ...]
        }

    Thread contract
    ---------------
    handle() and open_window() are safe to call from any thread.
    All tkinter work is marshalled onto the main thread via schedule_ui
    (which wraps overlay.schedule → root.after(0, func)).
    """

    __init__ = __init__
    _llm = property(_llm)
    _apps = property(_apps)
    _load = _load
    _save = _save
    handle = handle
    open_window = open_window
    public_state = public_state
    add_app = add_app
    remove_app = remove_app
    save_llm = save_llm
    _show = _show
    _run = _run
    _open_window = _open_window
    _build_window = _build_window
    _build_llm_section = _build_llm_section
    _build_apps_section = _build_apps_section
    _refresh_app_list = _refresh_app_list
    _remove_app = _remove_app
