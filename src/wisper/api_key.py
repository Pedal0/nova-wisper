"""Windows user-bound DPAPI protection for the meeting summary API key."""
import ctypes
from ctypes import wintypes
import json

from wisper.meeting_store import user_data_dir


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]


def _crypt(data: bytes, decrypt: bool) -> bytes:
    buffer = ctypes.create_string_buffer(data)
    source = _Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)))
    result = _Blob()
    api = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    function = api.CryptUnprotectData if decrypt else api.CryptProtectData
    function.argtypes = [ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                         ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
    function.restype = wintypes.BOOL
    if not function(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel.LocalFree(result.data)


def load_api_key(base_url: str | None = None) -> str:
    path = user_data_dir() / "summary-key.dpapi"
    if not path.exists():
        return ""
    text = _crypt(path.read_bytes(), True).decode("utf-8")
    if not text.startswith("{"):
        return text  # Legacy keys acquire an endpoint binding on the next settings save.
    value = json.loads(text)
    if base_url is not None and value["base_url"] != base_url.rstrip("/"):
        raise ValueError("La clé API ne correspond pas à cette URL. Vérifier les paramètres du compte rendu.")
    return value["key"]


def _write_key(data: bytes) -> None:
    path = user_data_dir() / "summary-key.dpapi"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not data:
        path.unlink(missing_ok=True)
        return
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def save_api_key(key: str, base_url: str = "") -> None:
    payload = json.dumps({"key": key, "base_url": base_url.rstrip("/")}).encode("utf-8")
    _write_key(_crypt(payload, False) if key else b"")


def save_summary_settings(path, config, key: str) -> None:
    from wisper.config import save_config
    secret = user_data_dir() / "summary-key.dpapi"
    previous = secret.read_bytes() if secret.exists() else b""
    save_api_key(key, config.summary_base_url)
    try:
        save_config(path, config)
    except Exception:
        _write_key(previous)
        raise
