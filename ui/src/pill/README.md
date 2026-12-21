# ui/src/pill — the dictation pill

The dictation pill: grows from a drop at the bottom centre and rises into place (the original tkinter pill), glass with a coloured beam (Alex's reference), and a label over the text naming the dictation's stage, paced so each one reads (PR #9's staged pill).

- `mod.rs` — declares the files below and re-exports `Pill`, `send`, `pill_overlay`, `preview_view`, `preview_init` and `PREVIEW_SCENES`.
- `constants.rs` — typing and appear timings, the frame time, the bars' waves, the sizes, the beam's period and dashes, and the preview scenes.
- `phase/` — enum `Phase`, the dictation's stage, and its methods.
- `pill/` — struct `Pill`, the overlay's state, and its methods.
- `now.rs` — seconds since the UI started, one clock for the stdin thread and the poll.
- `shape_width.rs` — the capsule's width while it grows from a drop.
- `beam_color.rs` — the beam's colour along its length.
- `beam.rs` — the beam's dashes marching round the edge.
- `view.rs` — draws the capsule, its beam, the bars and the text.
- `poll.rs` — the overlay's poll: ticks the pill at 60 fps while shown.
- `apply_visibility.rs` — shows or hides the native overlay.
- `pill_overlay.rs` — creates the pill overlay on the host app.
- `send.rs` — applies a pill message from the stdin thread.
- `preview_view.rs` — the headless preview: the pill over red and white stripes.
- `preview.rs` — a pill shown with a text, ticked up to a given time.
- `preview_init.rs` — the preview's default state.
- `tests.rs` — the pill's messages, typing, morph, beam and stages.
