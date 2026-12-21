from __future__ import annotations


def _run(self) -> None:
    import tkinter as tk
    try:
        self.root = tk.Tk()
    except tk.TclError as exc:
        self._error = exc
        self._ready.set()
        return
    self.root.withdraw()
    self._ready.set()
    self.root.mainloop()
    # Tcl panics if its interpreter is freed by another thread's garbage collector.
    self.root = None
    import gc
    gc.collect()
