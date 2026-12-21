# ui/src/pill/pill — the pill overlay's state

The pill overlay's state: typing, the flash timer, the fade and the queued stages.

- `mod.rs` — declares the files below and re-exports `Pill`.
- `pill.rs` — struct `Pill`.
- `default.rs` — `Default` for `Pill`: hidden, 380 px wide, listening.
- `apply.rs` — applies one message from Nova.
- `tick.rs` — advances typing, the flash timer and the fade.
- `advance.rs` — shows the queued stages in turn, each for at least its hold.
- `appear.rs` — starts showing the pill.
- `set_text.rs` — retypes only what changed.
- `formed.rs` — whether the drop has nearly become the pill.
- `label.rs` — the text typed so far.
- `placeholder.rs` — the hint shown while there is no text yet.
- `bar_half_heights.rs` — the five bars' half-heights.
- `progress.rs` — the morph's progress (tests only).
