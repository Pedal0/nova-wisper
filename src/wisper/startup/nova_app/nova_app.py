from wisper.startup.nova_app.init import __init__
from wisper.startup.nova_app.events.on_ui_event import on_ui_event
from wisper.startup.nova_app.build._build_ui import _build_ui
from wisper.startup.nova_app.build._build_features import _build_features
from wisper.startup.nova_app.events.guarded_press import guarded_press
from wisper.startup.nova_app.events.guarded_release import guarded_release
from wisper.startup.nova_app.events.on_toggle import on_toggle
from wisper.startup.nova_app.events.announce_ready import announce_ready
from wisper.startup.nova_app.events.on_pause_toggle import on_pause_toggle
from wisper.startup.nova_app.events.resources import resources
from wisper.startup.nova_app.events.apply_config import apply_config
from wisper.startup.nova_app.events.model_available import model_available
from wisper.startup.nova_app.events.on_model import on_model
from wisper.startup.nova_app.lifecycle.on_quit import on_quit
from wisper.startup.nova_app.build._build_windows import _build_windows
from wisper.startup.nova_app.lifecycle._start_background import _start_background
from wisper.startup.nova_app.lifecycle.run import run


class NovaApp:
    __init__ = __init__
    on_ui_event = on_ui_event
    _build_ui = _build_ui
    _build_features = _build_features
    guarded_press = guarded_press
    guarded_release = guarded_release
    on_toggle = on_toggle
    announce_ready = announce_ready
    on_pause_toggle = on_pause_toggle
    resources = resources
    apply_config = apply_config
    model_available = model_available
    on_model = on_model
    on_quit = on_quit
    _build_windows = _build_windows
    _start_background = _start_background
    run = run
