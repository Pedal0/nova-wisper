use rune::{El, col, row, text};

use crate::protocol::{AppEntry, Out, emit};
use crate::theme;
use crate::widgets::constants::TRASH;
use crate::widgets::icon_button;

use super::app_icon::app_icon;
use super::apps::Apps;
use super::mono::mono;

pub(super) fn app_row(s: &Apps, app: &AppEntry) -> El {
    let name = app.name.clone();
    let hovered = s.hovered.as_deref() == Some(app.name.as_str());
    let mut line = row().key(format!("app-{name}")).w_full().h(44.0).pl(10.0).pr(6.0).gap(12.0).center_y()
        .radius(theme::R_CARD).hover_fill(theme::panel())
        .child(app_icon(&app.name, s.icons.get(&app.path).and_then(Option::as_ref)))
        .child(col().grow(1.0).min_w(0.0)
            .child(text(app.name.clone()).font(theme::body()).color(theme::ink()))
            .child(text(app.path.clone()).font(mono()).color(theme::muted()).truncate()));
    if hovered {
        let remove = name.clone();
        line = line.child(icon_button(&TRASH, "Retirer", true, move |_: &mut Apps, _| emit(&Out::AppRemove { name: remove.clone() })));
    }
    line.on_hover_change(move |s: &mut Apps, on, _| {
        if on {
            s.hovered = Some(name.clone());
        } else if s.hovered.as_deref() == Some(name.as_str()) {
            s.hovered = None;
        }
    })
}
