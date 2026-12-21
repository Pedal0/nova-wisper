use rune::{El, row, text};

use crate::meetings::Meetings;
use crate::theme;
use crate::widgets::switch;

pub(super) fn toggle(t: &str, on: bool, flip: fn(&mut Meetings)) -> El {
    row().w_full().gap(10.0).center_y()
        .child(switch(on, t, move |s: &mut Meetings, _| flip(s)))
        .child(text(t.to_string()).font(theme::body()).color(theme::ink()).wrap().grow(1.0).min_w(0.0))
}
