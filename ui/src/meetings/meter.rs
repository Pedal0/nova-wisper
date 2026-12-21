use rune::{El, el, row, text};

use crate::theme;

pub(super) fn meter(label: &str, level: f32) -> El {
    row().gap(8.0).center_y()
        .child(text(label.to_string()).font(theme::meta()).color(theme::muted()))
        .child(el().w(120.0).h(6.0).radius(3.0).fill(theme::panel_hover())
            .child(el().w(120.0 * (level / 100.0).clamp(0.0, 1.0)).h(6.0).radius(3.0).fill(theme::action())))
}
