use rune::{Color, Cx, El, el, row};

use super::constants::{HEIGHT, RISE};
use super::pill::Pill;
use super::view::view;

/// Headless preview (`--window nova-pill --snap`): the pill over red and white stripes.
pub fn preview_view(s: &Pill, cx: &mut Cx<Pill>) -> El {
    let stripes = row().w_full().h_full().children((0..17).map(|i| {
        el().w(20.0).h_full().fill(if i % 2 == 0 { Color { r: 1.0, g: 0.0, b: 0.0, a: 1.0 } } else { Color::WHITE })
    }));
    el().w_full()
        .h_full()
        .child(stripes)
        .child(el().size(s.width, HEIGHT + RISE).pin(Some(50.0), Some(10.0), None, None).child(view(s, cx)))
}
