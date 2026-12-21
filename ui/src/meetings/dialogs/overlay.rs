use rune::{El, ScrollSpec, col, el, text};

use crate::meetings::Meetings;
use crate::theme;

use super::approve::approve;
use super::confirm::confirm;
use super::edit::edit;
use super::message::message;
use super::name::name;
use super::preflight::preflight;
use super::translate::translate;
use super::translation::translation;

/// The open dialog over the window's body, or nothing. Over Windows' blur (`acrylic`) a dark plate, for text
/// that reads over any content; without it a nearly fully frosted liquid-glass pane.
pub fn overlay(s: &Meetings, acrylic: bool) -> Option<El> {
    let d = s.state.dialog.as_ref()?;
    let content = match d.kind.as_str() {
        "preflight" => preflight(s, d),
        "edit" => edit(s, d),
        "name" => name(s, d),
        "translate" => translate(s, d),
        "approve" => approve(d),
        "translation" => translation(d),
        "confirm" => confirm(d),
        _ => message(d),
    };
    let card = col().key(format!("dialog-{}", d.id)).w(580.0).padding(20.0).gap(12.0).radius(16.0);
    let card = if acrylic {
        card.fill(theme::dialog_card()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
    } else {
        card.child(crate::lens::pane(16.0, 0.9))
    };
    let card = card.shadow(8.0, 24.0, theme::scrim())
        .role("dialog").label(d.title.clone())
        .child(text(d.title.clone()).font(theme::title()).color(theme::ink()))
        .child(content);
    Some(el().pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0)).fill(theme::scrim()).center().child(card.scroll(ScrollSpec { stick_bottom: false })))
}
