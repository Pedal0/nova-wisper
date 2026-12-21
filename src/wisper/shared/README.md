# shared — helpers used by several parts of Nova

Helpers used by several parts of Nova: files, HTTP, API key storage, logging, single instance, clipboard and startup entry.

- `acquire_instance.py` — Windows session mutex for the single running instance.
- `api_key/` — Windows DPAPI protection for the meeting summary API key.
- `files/` — User data folder and atomic JSON writing.
- `free_models/` — OpenRouter free-model fallback for the summary calls.
- `html_clipboard/` — Windows rich (HTML) clipboard writer.
- `http/` — Safety checks and redirect-free opening for API requests that carry a key.
- `setup_logging.py` — Console and rotating-file logging setup.
- `windows_startup/` — The Windows logon (Run key) entry that starts Nova.
