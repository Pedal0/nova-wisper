use rune::{El, text};

use crate::theme;

pub(super) fn label(t: &str) -> El {
    text(t.to_string()).font(theme::meta()).color(theme::muted())
}
