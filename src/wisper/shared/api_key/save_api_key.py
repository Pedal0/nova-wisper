import json

from wisper.shared.api_key._crypt import _crypt
from wisper.shared.api_key._write_key import _write_key


def save_api_key(key: str, base_url: str = "") -> None:
    payload = json.dumps({"key": key, "base_url": base_url.rstrip("/")}).encode("utf-8")
    _write_key(_crypt(payload, False) if key else b"")
