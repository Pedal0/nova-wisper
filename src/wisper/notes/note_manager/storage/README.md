# notes/note_manager/storage — reading and writing the notes JSON

Reading and writing the notes JSON file.

- `_load.py` — reads the notes list from disk; empty on error.
- `_save.py` — writes the notes atomically and reports a failure.
- `_save_edit.py` — replaces a note's text, stamps `edited_at`, saves.
- `_delete.py` — removes a note and saves, rolling back if the save fails.
