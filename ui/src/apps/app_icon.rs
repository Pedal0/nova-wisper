use rune::{El, Pixels, el, text};

use crate::theme;

/// The app's real icon, or its initial on a tile when the file has none.
pub(super) fn app_icon(name: &str, icon: Option<&Pixels>) -> El {
    if let Some(pixels) = icon {
        return el().size(24.0, 24.0).pixels(pixels);
    }
    let initial = name.chars().next().map(|c| c.to_uppercase().to_string()).unwrap_or_default();
    el().size(24.0, 24.0).radius(6.0).fill(theme::selection()).center()
        .child(text(initial).font(theme::button()).color(theme::ink()))
}
