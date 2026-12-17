from wisper.settings.settings_window.init import __init__
from wisper.settings.settings_window.open_window import open_window
from wisper.settings.settings_window.public_state import public_state
from wisper.settings.settings_window.save import save
from wisper.settings.settings_window._apply import _apply
from wisper.settings.settings_window._open import _open
from wisper.settings.settings_window._choose_folder import _choose_folder
from wisper.settings.settings_window.close import close
from wisper.settings.settings_window._save import _save


class SettingsWindow:
    __init__ = __init__
    open_window = open_window
    public_state = public_state
    save = save
    _apply = _apply
    _open = _open
    _choose_folder = _choose_folder
    close = close
    _save = _save
