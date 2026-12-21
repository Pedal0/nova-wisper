# ui/src/apps — the Applications window

The Applications window: apps "nova ouvre …" can launch. Python owns launcher.json; the command assistant's server, model and key are edited in Paramètres (Assistant tab), which a button opens.

- `mod.rs` — declares the files below and re-exports `Apps`, `view` and `PREVIEW_SCENES`.
- `apps.rs` — struct `Apps`, the window's state: the apps, the status, the app being added, the hovered row and the icons read so far.
- `adding.rs` — struct `Adding`: the picked file, its executable name and the name being typed.
- `default.rs` — `Apps::default`: no apps, nothing being added.
- `set_state.rs` — takes Nova's list and reads each new app's icon once.
- `begin_add.rs` — after the file picker: prefills the name from the file's description.
- `finish_add.rs` — the add to send to Nova; `None` when cancelled or the name is empty.
- `mono.rs` — the monospace meta style for paths.
- `app_icon.rs` — the app's real icon, or its initial on a tile when the file has none.
- `app_row.rs` — one app: icon, name and path, with a remove button on hover.
- `add_row.rs` — the card naming the app being added.
- `view.rs` — the window: the header, the list, the status and the footer's add button.
- `sample.rs` — four sample apps for the preview scenes.
- `constants.rs` — the preview scenes.
- `tests.rs` — prefilling a picked file and confirming an add.
