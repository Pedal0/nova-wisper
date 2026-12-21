# ui/tk/tk_host — withdrawn Tk root on its own thread

A withdrawn Tk root on its own thread for the tkinter windows the Rune UI does not draw yet.

- `tk_host.py` — the `TkHost` class, assembling its methods.
- `init.py` — constructor starting the Tk thread.
- `_run.py` — thread body creating the root and running its mainloop.
- `schedule.py` — runs a function on the Tk thread.
- `close.py` — destroys the root.
- `join.py` — waits for the Tk thread to end.
