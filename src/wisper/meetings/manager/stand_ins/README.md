# meetings/manager/stand_ins — Tk stand-in widgets for the Rune window

Minimal widget classes that answer the Tk calls MeetingManager makes when Rune draws the Réunions window.

- `_var.py` — `get`/`set` value holder replacing `tk.StringVar`.
- `_tree.py` — ordered rows and selection replacing the `ttk.Treeview`.
- `_text.py` — summary text with a revision counter replacing `tk.Text`.
- `_book.py` — selected-tab holder replacing the notebook.
- `_button.py` — option holder replacing a button.
- `_window.py` — shown/hidden state of the Rune window.
