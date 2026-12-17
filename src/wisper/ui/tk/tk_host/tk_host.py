from wisper.ui.tk.tk_host._run import _run
from wisper.ui.tk.tk_host.close import close
from wisper.ui.tk.tk_host.init import __init__
from wisper.ui.tk.tk_host.join import join
from wisper.ui.tk.tk_host.schedule import schedule


class TkHost:
    __init__ = __init__
    _run = _run
    schedule = schedule
    close = close
    join = join
