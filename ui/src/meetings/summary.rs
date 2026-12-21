use rune::{El, ScrollSpec, col, row, text_input};

use crate::theme;

use super::action::action;
use super::meetings::Meetings;

pub(super) fn summary(s: &Meetings) -> El {
    // Document-style (Return starts a new line) and inside a scrolling frame: a long summary stays in the box.
    let field = text_input(&s.summary, theme::body()).key("summary").on_edit(|s: &mut Meetings| &mut s.summary)
        .read_only(s.state.readonly).return_inserts_newline(true)
        .placeholder("Le compte rendu apparaît ici après Générer…".to_string(), theme::muted())
        .w_full().color(theme::ink());
    let editor = col().w_full().padding(12.0).radius(theme::R_CARD).fill(theme::panel())
        .border_gradient(1.0, theme::rim_top(), theme::rim_bottom()).child(field);
    col().w_full().h_full().gap(10.0)
        .child(row().gap(8.0)
            .child(action("Générer…", "generate", true))
            .child(action("Enregistrer les corrections", "save_summary", false))
            .child(action("Copier pour Outlook", "copy", false))
            .child(super::dialogs::export_button())
            .child(action("Traduire le CR…", "translate", false)))
        .child(editor.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0))
}
