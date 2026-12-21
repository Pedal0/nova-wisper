use rune::{El, col, row, spacer, text, text_input};

use crate::protocol::{Note, Out, emit};
use crate::theme;
use crate::widgets::constants::{COPY, PENCIL, TRASH};
use crate::widgets::{button, icon_button};

use super::notes::Notes;

pub(super) fn card(s: &Notes, note: &Note) -> El {
    let id = note.id.clone();
    if s.editing.as_deref() == Some(note.id.as_str()) {
        let actions = row().gap(8.0).justify_end()
            .child(button("Annuler", false, |s: &mut Notes, _| s.editing = None))
            .child(button("Enregistrer", true, |s: &mut Notes, _| {
                if let Some(out) = s.finish_edit() {
                    emit(&out);
                }
            }));
        return col().w_full().padding(10.0).gap(8.0).radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
            .child(text_input(&s.edit, theme::body()).on_edit(|s: &mut Notes| &mut s.edit)
                .min_h(64.0).padding(8.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink()))
            .child(actions);
    }
    let hovered = s.hovered.as_deref() == Some(note.id.as_str());
    let mut meta = row().w_full().h(22.0).center_y()
        .child(text(note.stamp.clone()).font(theme::meta()).color(theme::muted()))
        .child(spacer());
    if hovered {
        let (copy_text, edit_id, delete_id) = (note.text.clone(), id.clone(), id.clone());
        meta = meta
            .child(icon_button(&COPY, "Copier", false, move |_: &mut Notes, tx| tx.copy(copy_text.clone())))
            .child(icon_button(&PENCIL, "Modifier", false, move |s: &mut Notes, _| s.begin_edit(&edit_id)))
            .child(icon_button(&TRASH, "Supprimer", true, move |_: &mut Notes, _| emit(&Out::NoteDelete { id: delete_id.clone() })));
    }
    col().key(format!("note-{id}")).w_full().px(12.0).pt(8.0).pb(10.0).gap(2.0)
        .radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom()).hover_fill(theme::panel_hover())
        .on_hover_change(move |s: &mut Notes, on, _| {
            if on {
                s.hovered = Some(id.clone());
            } else if s.hovered.as_deref() == Some(id.as_str()) {
                s.hovered = None;
            }
        })
        .child(meta)
        .child(text(note.text.clone()).font(theme::body()).color(theme::ink()).w_full().wrap())
}
