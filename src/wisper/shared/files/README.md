# shared/files — Nova data folder and safe JSON writes

Where Nova keeps its data and how it writes JSON safely.

- `user_data_dir.py` — Folder for Nova's local data (`NOVA_DATA_DIR` or the local app data folder).
- `write_json.py` — Atomic JSON write with retries against Windows file locks.
