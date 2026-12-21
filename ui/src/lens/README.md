# ui/src/lens — liquid glass

Liquid glass, after the compositor of Rune's showreel example: each effect slot becomes a rune-fx layer. Glass panes refract what the window drew under them; tab bubbles share a blue drop that slides to the selected tab and merges into each bubble on its way (`LensParams::second`); the wallpaper gives them something to bend when Windows' blur is off (Windows 10, headless renders). Over Windows' blur the windows' cards are plates instead (`theme::card`), since a lens writes opaque pixels and would hide the desktop.

- `mod.rs` — declares the files below and re-exports `pane`, `bubble`, `backdrop`, `TabDrop` and `Glass`.
- `pane.rs` — a liquid-glass pane filling its parent: cards and dialogs.
- `bubble.rs` — a tab's glass bubble, carrying the drop's position.
- `tab_drop.rs` — struct `TabDrop`: where a tab bar's drop is, in tabs.
- `ease.rs` — `TabDrop::ease`: slides the drop toward the selected tab on an exponential ease.
- `shown.rs` — `TabDrop::shown`: where the view draws the drop (on its tab before the first frame, or with animations off).
- `drop_shape.rs` — the drop's circle between two bubbles' centres, and the bubble that holds it.
- `backdrop.rs` — the window's still mesh-gradient wallpaper slot.
- `layer.rs` — the rune-fx layer for each slot kind (wallpaper, glass, drop) and its glass parameters.
- `glass.rs` — struct `Glass`, the windows' compositor, and its `Compositor` impl: places the drop among the bubbles.
- `cache.rs` — struct `Cache`: the rune-fx renderer kept per GPU device and format.
- `constants.rs` — the effect slot ids `BACKDROP`, `GLASS`, `BUBBLE` and `DROP`, the drop's tint and the wallpaper's colours.
- `tests.rs` — each slot kind has a layer, the drop's place between bubbles, and its easing.
