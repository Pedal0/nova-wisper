use rune::{El, Tx, row, text};

use crate::theme;

/// A button: one shape everywhere, filled with the action colour when primary.
pub fn button<S: 'static>(label: &str, primary: bool, f: impl Fn(&mut S, &mut Tx) + 'static) -> El {
    let (fill, hover) = if primary { (theme::action(), theme::focus()) } else { (theme::panel_hover(), theme::selection()) };
    row()
        .h(30.0)
        .px(12.0)
        .center_y()
        .radius(theme::R_CONTROL)
        .fill(fill)
        .hover_fill(hover)
        .role("button")
        .label(label.to_string())
        .child(text(label.to_string()).font(theme::button()).color(if primary { rune::Color::WHITE } else { theme::ink() }))
        .on_press_tx(f)
}
