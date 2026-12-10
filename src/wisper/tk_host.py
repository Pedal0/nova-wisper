"""A withdrawn Tk root on its own thread for the tkinter windows the Rune UI does not draw yet."""
from __future__ import annotations

import threading
from collections.abc import Callable


class TkHost:
    def __init__(self, timeout: float = 10.0) -> None:
        self.root = None
        self._ready = threading.Event()
        self._error: Exception | None = None
        self._thread = threading.Thread(target=self._run, name="nova-tk", daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout) or self.root is None:
            raise RuntimeError(f"Tk unavailable: {self._error}")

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

    def schedule(self, func: Callable[[], None]) -> None:
        """Thread-safe: run `func` on the Tk thread (Tkinter marshals `after` to its own thread)."""
        self.root.after(0, func)

    def close(self) -> None:
        root = self.root
        if root is not None:
            root.after(0, root.destroy)

    def join(self, timeout: float | None = None) -> bool:
        self._thread.join(timeout)
        return not self._thread.is_alive()
