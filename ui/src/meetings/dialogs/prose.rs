use rune::{El, text};

use crate::theme;

pub(super) fn prose(t: &str) -> El {
    text(t.to_string()).font(theme::body()).color(theme::ink()).wrap().w_full()
}
