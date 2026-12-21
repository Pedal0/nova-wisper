from wisper.ui.rune.rune_tray._run_busy import _run_busy
from wisper.ui.rune.rune_tray.handle import handle
from wisper.ui.rune.rune_tray.init import __init__
from wisper.ui.rune.rune_tray.push import push
from wisper.ui.rune.rune_tray.refresh import refresh
from wisper.ui.rune.rune_tray.run_detached import run_detached
from wisper.ui.rune.rune_tray.stop import stop


class RuneTray:
    __init__ = __init__
    push = push
    run_detached = run_detached
    refresh = refresh
    stop = stop
    handle = handle
    _run_busy = _run_busy
