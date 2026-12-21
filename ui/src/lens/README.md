# ui/src/lens — liquid-glass lenses

Liquid-glass lenses: each `El::effect(LENS)` slot becomes a rune-fx lens that refracts and magnifies what Rune drew under it (tab labels), after the compositor of Rune's showreel example.

- `mod.rs` — declares the files below and re-exports `lens` and `Glass`.
- `lens.rs` — the lens element over the selected tab or choice.
- `glass.rs` — struct `Glass`, the windows' compositor, and its `Compositor` impl.
- `cache.rs` — struct `Cache`: the rune-fx renderer kept per GPU device and format.
- `params.rs` — the lens's bevel, depth, dispersion and magnification.
- `constants.rs` — `LENS`, the effect slot id.
