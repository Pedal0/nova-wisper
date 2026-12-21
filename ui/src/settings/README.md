# ui/src/settings — the Paramètres window

The Paramètres window: Python sends its tabs and fields (src/wisper/settings/constants.py stays the one list of them), this window edits drafts and sends them all back; Python converts, validates and answers with a status.

- `mod.rs` — declares the files below and re-exports `Settings`, `view`, `poll` and `PREVIEW_SCENES`.
- `settings.rs` — struct `Settings`, the window's state: sections, tab, drafts, API keys, startup, status and the tab drop.
- `poll.rs` — the window's poll: slides the tab drop to the selected tab.
- `draft.rs` — enum `Draft`: a field's value as edited (switch, choice or text).
- `set_state.rs` — takes Nova's state; a save's outcome keeps the drafts as typed.
- `toggle.rs` — flips a switch draft.
- `choose.rs` — sets a choice draft.
- `text_mut.rs` — a text draft's editor.
- `finish.rs` — the save message: every draft, the API keys and startup.
- `choice_label.rs` — French labels for the values stored in English.
- `segmented.rs` — a choice field as a segmented control.
- `input.rs` — a single-line text input routed to one editor.
- `line.rs` — a labelled line: the label, then its control.
- `field_line.rs` — one field's line with the control its draft needs.
- `extras.rs` — what a tab holds beyond its fields: buttons and the API key.
- `view.rs` — the window: the tabs, the current tab's card and note, and the footer with Enregistrer.
- `sample.rs` — the sample state read from `settings_sample.json`.
- `settings_sample.json` — a sample Paramètres state for the preview scenes and tests.
- `constants.rs` — `HINT`, the footer's default message, and the preview scenes.
- `tests.rs` — drafts sent back, a status, the API keys, the sample's tabs and the asked tab.
