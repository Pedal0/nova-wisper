import threading

_lock = threading.Lock()
_catalog: dict[str, tuple[float, list[str]]] = {}
_working: dict[tuple[str, str], str] = {}
