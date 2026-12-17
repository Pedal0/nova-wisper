from wisper.ui.tk.tray_app._choose_model import _choose_model
from wisper.ui.tk.tray_app._model_item import _model_item
from wisper.ui.tk.tray_app._quit import _quit
from wisper.ui.tk.tray_app._toggle import _toggle
from wisper.ui.tk.tray_app._toggle_pause import _toggle_pause
from wisper.ui.tk.tray_app._toggle_startup import _toggle_startup
from wisper.ui.tk.tray_app.init import __init__
from wisper.ui.tk.tray_app.refresh import refresh
from wisper.ui.tk.tray_app.run_detached import run_detached
from wisper.ui.tk.tray_app.stop import stop


class TrayApp:
    """System tray icon: toggles listening, opens notes, quits the app."""

    __init__ = __init__
    _toggle = _toggle
    _toggle_pause = _toggle_pause
    _model_item = _model_item
    _choose_model = _choose_model
    _toggle_startup = _toggle_startup
    _quit = _quit
    stop = stop
    run_detached = run_detached
    refresh = refresh
