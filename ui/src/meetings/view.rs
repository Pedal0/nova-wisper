use rune::{Cx, El, ScrollSpec, col, el, row, text};

use crate::theme;

use super::action::action;
use super::meeting_row::meeting_row;
use super::meetings::Meetings;
use super::meter::meter;
use super::summary::summary;
use super::tabs::tabs;
use super::transcript::transcript;

pub fn view(s: &Meetings, cx: &mut Cx<Meetings>) -> El {
    let acrylic = cx.window_backdrop().is_active();
    let record = if s.state.recording { "Arrêter l’enregistrement" } else { "Enregistrer une réunion" };
    let toolbar = row().w_full().px(16.0).pt(14.0).pb(10.0).gap(8.0).center_y()
        .child(action(record, "record", true))
        .child(super::dialogs::import_button(&s.state.import_types))
        .child(action("Reprendre la transcription", "resume", false))
        .child(action("Annuler le traitement", "cancel", false))
        .child(el().grow(1.0))
        .child(action("Supprimer la réunion", "delete", false));
    let list = if s.state.items.is_empty() {
        col().padding(12.0).child(text("Aucune réunion enregistrée.").font(theme::meta()).color(theme::muted()))
    } else {
        col().w_full().gap(2.0).children(s.state.items.iter().map(|m| meeting_row(s, &m.id, &m.title, &m.state)))
    };
    let right = if s.state.selected.is_none() {
        col().w_full().h_full().center()
            .child(text("Choisir une réunion dans la liste.").font(theme::body()).color(theme::muted()))
    } else {
        col().w_full().h_full().gap(10.0).child(tabs(s, s.drop.shown(s.state.tab, cx.is_reduced_motion()))).child(if s.state.tab == 1 { summary(s, acrylic) } else { transcript(s) }.grow(1.0).min_h(0.0))
    };
    let body = row().w_full().px(16.0).gap(14.0)
        .child(theme::card(acrylic).w(250.0).h_full().padding(6.0)
            .child(list.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0)))
        .child(right.grow(1.0).min_w(0.0));
    let level = |source: &str| s.state.levels.get(source).copied().unwrap_or(0.0);
    let mut footer = col().w_full().px(16.0).py(10.0).gap(4.0).border_sides([1.0, 0.0, 0.0, 0.0], theme::hairline())
        .child(text(s.state.status.clone()).font(theme::meta()).color(theme::ink()).wrap().w_full());
    if !s.state.summary_status.is_empty() {
        footer = footer.child(text(s.state.summary_status.clone()).font(theme::meta()).color(theme::muted()).wrap().w_full());
    }
    if s.state.recording {
        footer = footer.child(row().gap(20.0).pt(4.0).child(meter("Micro", level("microphone"))).child(meter("Son PC", level("system"))));
    }
    // A dialog covers the body only: the toolbar (Stop recording) stays usable while it waits.
    let middle = el().w_full().grow(1.0).min_h(0.0).child(body.w_full().h_full()).children(super::dialogs::overlay(s, acrylic));
    theme::glass_window(col().w_full().h_full(), acrylic)
        .child(toolbar)
        .child(middle)
        .child(footer)
}
