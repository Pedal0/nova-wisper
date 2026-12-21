# ui/src/theme — design tokens

Design tokens (docs/superpowers/specs/2026-12-08-rune-ui-design.md, amendment of 2026-12-09): the original tkinter pill and PR #8's window palette.

- `mod.rs` — declares the files below, allows dead code and re-exports the tokens as `crate::theme::…`.
- `colors.rs` — the `colors!` macro and its 34 colour functions.
- `srgb.rs` — converts an sRGB colour to the linear values Rune expects here.
- `constants.rs` — `GLIDE` motion curve, corner radii and the font families.
- `glass_window.rs` — a window root: a light tint over Windows' blur, or slate under the liquid-glass wallpaper.
- `card.rs` — a card: a translucent plate over Windows' blur, or a frosted liquid-glass pane.
- `indicator.rs` — the glass chip under the selected tab or choice.
- `mix.rs` — blends two colours.
- `title.rs` — text style for window titles.
- `body.rs` — text style for body text.
- `meta.rs` — text style for small secondary text.
- `button.rs` — text style for button labels.
- `pill_label.rs` — text style for the pill's stage label.
- `pill_font.rs` — text style for the pill's text.
- `tests.rs` — checks that colours are linearised from sRGB.
