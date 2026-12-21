# ui/src/tray — tray icon and native menu

The tray icon and its native menu, rebuilt from each `tray` state Nova sends. The menu is the native Windows one: it cannot take the glass look.

- `mod.rs` — declares the files below and re-exports `menu`, `icon`, `create` and `TrayItem`.
- `menu.rs` — the menu for one tray state.
- `icon.rs` — the tray disc, blue, or red while a meeting records.
- `create.rs` — creates the tray icon; it offers only "Quitter" until Nova's first state.
- `tests.rs` — menu labels and enabled items per state.
