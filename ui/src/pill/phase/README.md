# ui/src/pill/phase — dictation stage label over the pill

Where the dictation is, shown as a label over the pill's text.

- `mod.rs` — declares the files below and re-exports `Phase`.
- `phase.rs` — enum `Phase`: listening, preview, processing, final, inserting, inserted, status.
- `label.rs` — the stage's French label.
- `color.rs` — the stage label's colour.
- `hold.rs` — the least time a stage stays before the next queued one shows.
- `named.rs` — the stage a `pill.phase` message names.
