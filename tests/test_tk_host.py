import threading

import pytest

from wisper.ui.tk.tk_host.tk_host import TkHost


def test_tk_host_runs_windows_on_its_own_thread():
    try:
        host = TkHost()
    except RuntimeError as exc:
        pytest.skip(str(exc))
    built = threading.Event()
    seen = {}

    def build():
        import tkinter as tk
        window = tk.Toplevel(host.root)
        seen["thread"] = threading.current_thread().name
        seen["exists"] = bool(window.winfo_exists())
        built.set()

    try:
        host.schedule(build)
        assert built.wait(5)
        assert seen == {"thread": "nova-tk", "exists": True}
    finally:
        host.close()
    assert host.join(5)
