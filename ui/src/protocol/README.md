# ui/src/protocol — JSON-line messages between Nova and the UI

Messages between Nova (Python) and this UI: UTF-8 JSON, one object per line.

- `mod.rs` — declares the files below and re-exports their items as `crate::protocol::…`.
- `in_msg.rs` — enum `In`: every message Python sends, tagged by `"t"`.
- `out_msg.rs` — enum `Out`: every event the UI sends back, tagged by `"e"`.
- `parse_line.rs` — reads one line into an `In`, or `None` for anything unreadable.
- `emit.rs` — writes one `Out` line to stdout and flushes it.
- `tray_state.rs` — struct `TrayState`: the tray menu's state.
- `model_entry.rs` — struct `ModelEntry`: one dictation model in the tray menu.
- `note.rs` — struct `Note`: one dictated note.
- `apps_state.rs` — struct `AppsState`: the Applications window's state.
- `app_entry.rs` — struct `AppEntry`: one launchable application.
- `status.rs` — struct `Status`: a status line and whether it is a success.
- `settings_state.rs` — struct `SettingsState`: the Paramètres window's tabs, key flags and status.
- `section.rs` — struct `Section`: one Paramètres tab.
- `field.rs` — struct `Field`: one Paramètres field.
- `value.rs` — enum `Value`: a field value, boolean or text.
- `meetings_state.rs` — struct `MeetingsState`: the Réunions window's state.
- `meeting_item.rs` — struct `MeetingItem`: one meeting in the list.
- `segment.rs` — struct `Segment`: one transcribed passage.
- `dialog.rs` — struct `Dialog`: the meeting dialog on top.
- `choice.rs` — struct `Choice`: one key and label choice in a dialog.
- `tests.rs` — parsing and serialising tests.
