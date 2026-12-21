# notes/note_manager/window — the tk notepad window

The tk notepad window. All methods here MUST run on the tk main thread.

- `_open_or_refresh.py` — publishes to Rune, or builds/raises the tk window.
- `_build_window.py` — creates the Toplevel, header and scrollable list.
- `_refresh_list.py` — redraws the note cards, newest first.
- `_note_row.py` — builds one note card in read mode.
- `_render_read_mode.py` — fills a card with timestamp, Copy/Edit/delete actions and text.
- `_start_edit.py` — swaps a card to edit mode with Save and Cancel.
- `_copy.py` — copies a note's text to the clipboard.
