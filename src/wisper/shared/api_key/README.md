# shared/api_key — DPAPI protection for the summary API key

Windows user-bound DPAPI protection for the meeting summary API key.

- `_blob.py` — The ctypes `DATA_BLOB` structure.
- `_crypt.py` — Encrypts or decrypts bytes with DPAPI.
- `_write_key.py` — Writes or removes the key file atomically.
- `load_api_key.py` — Reads the stored key and checks it matches the API URL.
- `save_api_key.py` — Encrypts and stores the key bound to its API URL.
- `save_summary_settings.py` — Saves the key and the config together, restoring the key if the config write fails.
