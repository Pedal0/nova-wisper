from wisper.shared.api_key._write_key import _write_key
from wisper.shared.api_key.save_api_key import save_api_key
from wisper.shared.files.user_data_dir import user_data_dir


def save_summary_settings(path, config, key: str) -> None:
    from wisper.config.save_config import save_config
    secret = user_data_dir() / "summary-key.dpapi"
    previous = secret.read_bytes() if secret.exists() else b""
    save_api_key(key, config.summary_base_url)
    try:
        save_config(path, config)
    except Exception:
        _write_key(previous)
        raise
