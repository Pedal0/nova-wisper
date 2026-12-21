use rune::{Cx, El, ScrollSpec, col, row, text};

use crate::theme;

use super::card::card;
use super::constants::HINT;
use super::notes::Notes;

pub fn view(s: &Notes, cx: &mut Cx<Notes>) -> El {
    let acrylic = cx.window_backdrop().is_active();
    let header = row().w_full().px(16.0).pt(14.0).pb(10.0).gap(8.0).center_y()
        .child(text("Notes").font(theme::title()).color(theme::ink()))
        .child(text(s.items.len().to_string()).font(theme::meta()).color(theme::muted()));
    let body = if s.items.is_empty() {
        col().w_full().padding(24.0).gap(6.0)
            .child(text("Aucune note pour l’instant.").font(theme::body()).color(theme::ink()))
            .child(text(HINT).font(theme::meta()).color(theme::muted()))
    } else {
        col().w_full().px(8.0).pb(8.0).gap(6.0).children(s.items.iter().map(|n| card(s, n, acrylic)))
    };
    let footer = row().w_full().px(16.0).py(10.0).border_sides([1.0, 0.0, 0.0, 0.0], theme::hairline())
        .child(text(HINT).font(theme::meta()).color(theme::muted()));
    theme::glass_window(col().w_full().h_full(), acrylic)
        .child(header)
        .child(body.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0))
        .child(footer)
}
