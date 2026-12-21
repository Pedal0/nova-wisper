use rune::{El, row, text};

use crate::theme;

pub(super) fn line(label: &str, control: El) -> El {
    row().w_full().gap(16.0).py(7.0).center_y()
        .child(text(label.to_string()).font(theme::body()).color(theme::ink()).wrap().w(230.0))
        // A row, so switches and choices keep their own width while inputs grow.
        .child(row().grow(1.0).min_w(0.0).child(control))
}
