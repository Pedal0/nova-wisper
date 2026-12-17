use rune::{Color, El, Tx, el, row};

use crate::theme;

pub fn switch<S: 'static>(on: bool, label: &str, f: impl Fn(&mut S, &mut Tx) + 'static) -> El {
    let knob = el().size(16.0, 16.0).radius(8.0).fill(Color::WHITE);
    let track = row().w(36.0).h(20.0).px(2.0).radius(10.0).center_y()
        .fill(if on { theme::action() } else { theme::panel_hover() })
        .role("switch").label(label.to_string()).on_press_tx(f);
    if on { track.justify_end().child(knob) } else { track.child(knob) }
}
