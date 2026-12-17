# ui/src

nova-ui: Nova's visible UI. Nova (Python) starts it and drives it over stdin/stdout.

- `main.rs` — entry point: declares the modules, builds the windows and routes each line Nova sends.
- `pill.rs` — the dictation pill overlay, its stages and its preview scenes.
- `tray.rs` — the tray icon and its native menu, rebuilt from each `tray` state.
- `notes.rs` — the Notes window.
- `apps.rs` — the Applications window.
- `settings.rs` — the Paramètres window.
- `settings_sample.json` — a sample Paramètres state for the preview scenes and tests.
- `meetings.rs` — the Réunions window.
- `dialogs.rs` — the Réunions window's dialogs, drawn as glass cards over its body.
- `protocol/` — the JSON line messages exchanged with Nova.
- `theme/` — design tokens: colours, text styles, radii and the glass helpers.
- `lens/` — the liquid-glass lens effect and the windows' compositor.
- `widgets/` — buttons, the switch and the icons shared by the windows.
- `win_icons/` — an executable's icon and description, read through Win32.
