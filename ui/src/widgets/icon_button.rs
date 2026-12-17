use rune::{El, Icon, Tx, el, icon};

use crate::theme;

/// A small icon button that shows its name to screen readers and on hover.
pub fn icon_button<S: 'static>(glyph: &'static Icon, label: &'static str, danger: bool, f: impl Fn(&mut S, &mut Tx) + 'static) -> El {
    el().size(26.0, 22.0)
        .radius(6.0)
        .center()
        .hover_fill(theme::panel_hover())
        .role("button")
        .label(label)
        .child(icon(glyph, 14.0).color(if danger { theme::danger() } else { theme::muted() }))
        .on_press_tx(f)
}
