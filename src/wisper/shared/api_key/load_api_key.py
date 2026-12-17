import json

from wisper.shared.api_key._crypt import _crypt
from wisper.shared.files.user_data_dir import user_data_dir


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
