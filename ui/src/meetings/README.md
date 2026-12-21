# ui/src/meetings — the Réunions window

The Réunions window. src/wisper/meetings/manager/ keeps the whole meeting lifecycle (recording, transcription, consent and approval dialogs); this window shows what it publishes and sends back clicks and the summary as typed.

- `mod.rs` — declares the files below and re-exports `Meetings`, `view`, `after_turn`, `on_close`, `poll` and `PREVIEW_SCENES`.
- `meetings.rs` — struct `Meetings`, the window's state: Nova's state, the passages, the summary editor, the open dialog's draft and the tab drop.
- `poll.rs` — the window's poll: slides the tab drop to the selected tab.
- `apply.rs` — takes Nova's state; a state without text keeps the editor.
- `typed.rs` — the typed summary to send to Nova, tagged with its meeting.
- `after_turn.rs` — runs after every turn and sends the typed summary.
- `on_close.rs` — closing the window asks Nova to hide it.
- `action.rs` — a button sending a meeting action to Nova.
- `meeting_row.rs` — one meeting in the list.
- `segment_row.rs` — one transcribed passage: time, speaker and text.
- `tabs.rs` — the transcript and summary tabs: glass bubbles that the blue drop slides between.
- `transcript.rs` — the transcript tab: the passages and their actions.
- `summary.rs` — the summary tab: its actions and the editor.
- `meter.rs` — a level meter while recording.
- `view.rs` — the window: the toolbar, the list, the tabs, the footer and the open dialog over the body.
- `with_dialog.rs` — opens a dialog in a preview scene.
- `sample.rs` — sample meetings and passages for the preview scenes and tests.
- `constants.rs` — the preview scenes.
- `dialogs/` — the window's dialogs, drawn as glass cards over its body.
- `tests.rs` — a state without text keeps the editor; typing is sent once with its meeting.
