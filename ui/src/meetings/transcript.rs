use rune::{El, ScrollSpec, col, row, text};

use crate::theme;

use super::action::action;
use super::meetings::Meetings;
use super::segment_row::segment_row;

pub(super) fn transcript(s: &Meetings) -> El {
    let list = if s.segments.is_empty() {
        col().padding(16.0).child(text("Aucun passage transcrit pour l’instant.").font(theme::body()).color(theme::muted()))
    } else {
        col().w_full().gap(2.0).children(s.segments.iter().map(|segment| segment_row(s, segment)))
    };
    col().w_full().h_full().gap(10.0)
        .child(list.scroll(ScrollSpec { stick_bottom: s.state.recording }).grow(1.0).min_h(0.0))
        .child(row().gap(8.0)
            .child(action("Écouter", "listen", false))
            .child(action("Corriger / attribuer", "edit", false))
            .child(action("Nommer / mémoriser la voix", "name", false)))
}
