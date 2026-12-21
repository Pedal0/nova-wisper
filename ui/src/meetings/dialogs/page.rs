use rune::{El, ScrollSpec, col, text};

use crate::theme;

/// A long read-only text (the request to send, a translation) in its own scroll area.
pub(super) fn page(t: &str, height: f32, mono: bool) -> El {
    let font = if mono { theme::meta().family(rune::tok::Family::Mono) } else { theme::body() };
    col().w_full().padding(10.0).radius(theme::R_CONTROL).fill(theme::ground())
        .child(text(t.to_string()).font(font).color(theme::ink()).wrap().w_full())
        .scroll(ScrollSpec { stick_bottom: false }).h(height)
}
