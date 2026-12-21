from wisper.dictation.hotkey._dispatch import _dispatch
from wisper.dictation.hotkey._handle_blocking import _handle_blocking
from wisper.dictation.hotkey.init import __init__
from wisper.dictation.hotkey.start import start
from wisper.dictation.hotkey.stop import stop


class HotkeyListener:
    """Hold-to-talk: on_press on first keydown, on_release on keyup.

    Uses a global blocking hook and swallows the PTT key (returns False), so
    the OS never sees it.  This is required for realtime typing: text is
    injected while the PTT key is still physically held, and a visible
    modifier (right ctrl) would turn every injected letter into a
    Ctrl+<letter> shortcut in the foreground app.
    """

    __init__ = __init__
    _dispatch = _dispatch
    _handle_blocking = _handle_blocking
    start = start
    stop = stop
