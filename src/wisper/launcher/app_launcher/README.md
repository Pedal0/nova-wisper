# launcher/app_launcher — AppLauncher, voice-triggered app opener/closer

`AppLauncher`: voice-triggered app opener/closer with a management UI.

- `app_launcher.py` — the class; attaches its methods and documents the data format and thread contract.
- `init.py` — constructor: loads the launcher JSON file and sets up the UI state.
- `storage/` — the LLM and app lists as properties, loading and saving the JSON file.
- `api/` — thread-safe entry points, Rune state publishing and the background LLM run.
- `window/` — the tk window; all methods MUST run on the tk main thread.
