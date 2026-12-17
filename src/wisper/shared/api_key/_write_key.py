from wisper.shared.files.user_data_dir import user_data_dir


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
