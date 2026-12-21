# launcher/app_launcher/storage — launcher data and its JSON file

Access to the launcher data and its JSON file.

- `_llm.py` — property: the LLM settings, created with defaults when missing.
- `_apps.py` — property: the list of registered apps.
- `_load.py` — reads the launcher JSON file, falling back to the defaults.
- `_save.py` — writes the launcher JSON file and reports a failure to the user.
