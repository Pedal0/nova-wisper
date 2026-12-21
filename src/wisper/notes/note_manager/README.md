# notes/note_manager — NoteManager, voice note storage and notepad

`NoteManager`: voice-captured note storage (JSON) with a Toplevel notepad UI.

- `note_manager.py` — the class; attaches its methods and documents the thread contract.
- `init.py` — constructor: loads the notes and sets up the UI state.
- `storage/` — loading and saving the JSON file, plus the mutations that persist.
- `api/` — thread-safe entry points called from outside.
- `window/` — the tk notepad window.
