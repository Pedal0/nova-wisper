# notes/note_manager/api — public methods, safe from any thread

Public methods: safe to call from any thread, they marshal the work through `schedule_ui`.

- `on_note.py` — saves a dictated note and opens the notepad.
- `open_window.py` — opens or raises the notepad.
- `edit.py` — applies an edit coming from the Rune Notes window.
- `delete.py` — applies a deletion coming from the Rune Notes window.
- `public_items.py` — the notes, newest first, with display dates, for the Rune UI.
