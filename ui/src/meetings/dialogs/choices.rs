use rune::{El, ScrollSpec, col, row, text};

use crate::meetings::Meetings;
use crate::theme;

/// Selectable rows (devices, speakers); `pick` stores the chosen value in the draft.
pub(super) fn choices(options: Vec<(String, String)>, current: &str, pick: fn(&mut Meetings, String)) -> El {
    col().w_full().gap(2.0).children(options.into_iter().map(|(value, shown)| {
        let selected = value == current;
        let line = row().key(format!("choice-{value}")).w_full().px(10.0).py(5.0).radius(theme::R_CONTROL)
            .role("radio").label(shown.clone())
            .child(text(shown).font(theme::meta()).color(if selected { theme::ink() } else { theme::muted() }).truncate())
            .on_press_tx(move |s: &mut Meetings, _| pick(s, value.clone()));
        if selected { line.fill(theme::selection()) } else { line.hover_fill(theme::panel_hover()) }
    }))
    .scroll(ScrollSpec { stick_bottom: false }).max_h(112.0)
}
