# ui/src/meetings/dialogs — the Réunions window's dialogs

The Réunions window's dialogs, drawn as glass cards over its body; the toolbar stays usable (Stop recording included). src/wisper/meetings/manager/ decides everything: each button sends the dialog's answer back and Python checks it (consent before recording, an explicit Envoyer before any API request).

- `mod.rs` — declares the files below and re-exports `Draft`, `overlay`, `import_button` and `export_button`.
- `draft.rs` — struct `Draft`: what is typed or chosen in the open dialog.
- `follow.rs` — keeps the draft while Nova refreshes its dialog, resets it when another opens.
- `reply.rs` — sends the dialog's answer to Nova.
- `answer_button.rs` — a button answering the open dialog with a fixed answer.
- `input.rs` — a single-line text input routed to one draft field.
- `label.rs` — a muted label.
- `prose.rs` — a wrapped paragraph.
- `page.rs` — a long read-only text in its own scroll area.
- `toggle.rs` — a switch with its label.
- `choices.rs` — selectable rows (devices, speakers).
- `device.rs` — a device's name, or the Windows default.
- `actions.rs` — the dialog's button row.
- `preflight.rs` — before recording: title, devices, consent and live minutes.
- `edit.rs` — correcting a passage: speaker, text, echo and merge.
- `name.rs` — naming a voice.
- `translate.rs` — choosing the target language of a translation.
- `approve.rs` — the request to send, for an explicit Envoyer.
- `translation.rs` — a finished translation: copy, HTML export, close.
- `confirm.rs` — a yes/no confirmation.
- `message.rs` — a message with OK.
- `overlay.rs` — the open dialog over the window's body, or nothing.
- `import_button.rs` — the toolbar's import: the file dialog, then the path to Nova.
- `export_button.rs` — the minutes' HTML export: the save dialog, then the destination to Nova.
- `tests.rs` — a draft survives refreshes and resets for a new dialog.
