# ui/src/notes — the Notes window

The Notes window: notes dictated with "nova note …", newest first; Python owns notes.json.

- `mod.rs` — declares the files below and re-exports `Notes`, `view` and `PREVIEW_SCENES`.
- `notes.rs` — struct `Notes`, the window's state: the notes, the one being edited and the hovered card.
- `default.rs` — `Notes::default`: no notes, nothing edited.
- `set_items.rs` — takes Nova's notes and drops an edit whose note disappeared.
- `begin_edit.rs` — opens a note's text in the editor.
- `finish_edit.rs` — the edit to send to Nova; `None` when cancelled or left empty.
- `card.rs` — one note: its stamp, text and hover actions, or the editor with Annuler and Enregistrer.
- `view.rs` — the window: the header with the count, the cards or the empty hint, and the footer hint.
- `sample.rs` — three sample notes for the preview scenes.
- `constants.rs` — `HINT`, the "nova note" hint, and the preview scenes.
- `tests.rs` — editing a note: trimmed text, empty edit, vanished note.
