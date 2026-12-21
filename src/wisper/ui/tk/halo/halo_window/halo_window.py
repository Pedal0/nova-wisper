from wisper.ui.tk.halo.halo_window.close import close
from wisper.ui.tk.halo.halo_window.hide import hide
from wisper.ui.tk.halo.halo_window.init import __init__
from wisper.ui.tk.halo.halo_window.update import update


class HaloWindow:
    """A non-activating, click-through Win32 layer kept below the Tk root."""

    __init__ = __init__
    update = update
    hide = hide
    close = close
