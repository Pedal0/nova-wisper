from wisper.ui.rune.rune_ui._read import _read
from wisper.ui.rune.rune_ui.init import __init__
from wisper.ui.rune.rune_ui.send import send
from wisper.ui.rune.rune_ui.start import start
from wisper.ui.rune.rune_ui.stop import stop
from wisper.ui.rune.rune_ui.wait import wait


class RuneUI:
    """The UI process. Started at construction so messages sent before `start()` wait in the pipe."""

    __init__ = __init__
    start = start
    send = send
    stop = stop
    wait = wait
    _read = _read
