use rune::{El, col, row, text, text_input};

use crate::protocol::emit;
use crate::theme;
use crate::widgets::button;

use super::adding::Adding;
use super::apps::Apps;
use super::mono::mono;

pub(super) fn add_row(adding: &Adding) -> El {
    col().w_full().padding(10.0).gap(8.0).radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
        .child(text("Nom pour la commande vocale").font(theme::meta()).color(theme::muted()))
        .child(text_input(&adding.name, theme::body()).single_line().on_edit(|s: &mut Apps| &mut s.adding.as_mut().unwrap().name)
            .px(10.0).py(7.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink()))
        .child(text(adding.path.clone()).font(mono()).color(theme::muted()).truncate())
        .child(row().gap(8.0).justify_end()
            .child(button("Annuler", false, |s: &mut Apps, _| s.adding = None))
            .child(button("Ajouter l’application", true, |s: &mut Apps, _| {
                if let Some(out) = s.finish_add() {
                    emit(&out);
                }
            })))
}
