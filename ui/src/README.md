# ui/src — nova-ui, Nova's visible Rust UI

nova-ui: Nova's visible UI. Nova (Python) starts it and drives it over stdin/stdout.

- `main.rs` — entry point: declares the modules, builds the windows and feeds each line Nova sends to the dispatcher.
- `constants.rs` — `FONTS`, the embedded fonts, and `TOOLING_FLAGS`, Rune's headless tooling flags.
- `glass.rs` — a Nova window: transparent, with the glass compositor.
- `spec.rs` — a window spec with Nova's fonts and families.
- `dispatcher/` — routes each message Nova sends to the pill, the tray or a window.
- `pill/` — the dictation pill overlay, its stages and its preview scenes.
- `tray/` — the tray icon and its native menu, rebuilt from each `tray` state.
- `notes/` — the Notes window.
- `apps/` — the Applications window.
- `settings/` — the Paramètres window and its sample state.
- `meetings/` — the Réunions window and its dialogs.
- `protocol/` — the JSON line messages exchanged with Nova.
- `theme/` — design tokens: colours, text styles, radii and the glass helpers.
- `lens/` — the liquid-glass lens effect and the windows' compositor.
- `widgets/` — buttons, the switch and the icons shared by the windows.
- `win_icons/` — an executable's icon and description, read through Win32.
