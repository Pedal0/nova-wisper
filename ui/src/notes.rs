//! The Notes window: notes dictated with "nova note …", newest first; Python owns notes.json.

use rune::{Cx, El, Icon, ScrollSpec, TextEdit, Tx, col, el, icon, row, spacer, text, text_input};

use crate::protocol::{Note, Out, emit};
use crate::theme;

// Lucide glyphs (ISC), drawn in the current colour.
pub static COPY: Icon = Icon {
    name: "copy",
    view: 24.0,
    body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></g>"#,
};
pub static PENCIL: Icon = Icon {
    name: "pencil",
    view: 24.0,
    body: r#"<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497zM15 5l4 4"/>"#,
};
pub static TRASH: Icon = Icon {
    name: "trash",
    view: 24.0,
    body: r#"<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M10 11v6m4-6v6m5-11v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>"#,
};

const HINT: &str = "Dis « nova note » puis ton texte.";

pub struct Notes {
    pub items: Vec<Note>,
    pub editing: Option<String>,
    pub edit: TextEdit,
    hovered: Option<String>,
}

impl Default for Notes {
    fn default() -> Self {
        Self { items: Vec::new(), editing: None, edit: TextEdit::new(""), hovered: None }
    }
}

impl Notes {
    pub fn set_items(&mut self, items: Vec<Note>) {
        if self.editing.as_ref().is_some_and(|id| !items.iter().any(|n| &n.id == id)) {
            self.editing = None;
        }
        self.items = items;
    }

    pub fn begin_edit(&mut self, id: &str) {
        if let Some(note) = self.items.iter().find(|n| n.id == id) {
            self.edit = TextEdit::new(note.text.clone());
            self.edit.focused = true;
            self.editing = Some(id.to_string());
        }
    }

    /// The edit to send to Nova; `None` when cancelled or left empty.
    pub fn finish_edit(&mut self) -> Option<Out> {
        let id = self.editing.take()?;
        let text = self.edit.text.trim().to_string();
        (!text.is_empty()).then_some(Out::NoteEdit { id, text })
    }
}

/// A small icon button that shows its name to screen readers and on hover.
pub fn icon_button<S: 'static>(glyph: &'static Icon, label: &'static str, danger: bool, f: impl Fn(&mut S, &mut Tx) + 'static) -> El {
    el().size(26.0, 22.0)
        .radius(6.0)
        .center()
        .hover_fill(theme::panel_hover())
        .role("button")
        .label(label)
        .child(icon(glyph, 14.0).color(if danger { theme::danger() } else { theme::muted() }))
        .on_press_tx(f)
}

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

fn card(s: &Notes, note: &Note) -> El {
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

pub fn view(s: &Notes, _: &mut Cx<Notes>) -> El {
    let header = row().w_full().px(16.0).pt(14.0).pb(10.0).gap(8.0).center_y()
        .child(text("Notes").font(theme::title()).color(theme::ink()))
        .child(text(s.items.len().to_string()).font(theme::meta()).color(theme::muted()));
    let body = if s.items.is_empty() {
        col().w_full().padding(24.0).gap(6.0)
            .child(text("Aucune note pour l’instant.").font(theme::body()).color(theme::ink()))
            .child(text(HINT).font(theme::meta()).color(theme::muted()))
    } else {
        col().w_full().px(8.0).pb(8.0).gap(6.0).children(s.items.iter().map(|n| card(s, n)))
    };
    let footer = row().w_full().px(16.0).py(10.0).border_sides([1.0, 0.0, 0.0, 0.0], theme::hairline())
        .child(text(HINT).font(theme::meta()).color(theme::muted()));
    theme::glass_window(col().w_full().h_full())
        .child(header)
        .child(body.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0))
        .child(footer)
}

fn sample() -> Notes {
    let note = |id: &str, stamp: &str, text: &str| Note { id: id.into(), text: text.into(), stamp: stamp.into() };
    let mut notes = Notes::default();
    notes.set_items(vec![
        note("a", "Aujourd’hui, 21:42", "Appeler le garage pour le contrôle technique avant vendredi."),
        note("b", "Aujourd’hui, 18:05", "Refaire les fenêtres de Nova avec Rune, en gardant la bulle d’origine."),
        note("c", "Hier, 09:12", "Acheter du café et des piles AA."),
    ]);
    notes
}

pub const PREVIEW_SCENES: &[(&str, fn(&mut Notes))] = &[
    ("notes-sample", |s| {
        *s = sample();
        s.hovered = Some("a".into());
    }),
    ("notes-empty", |s| *s = Notes::default()),
    ("notes-editing", |s| {
        *s = sample();
        s.begin_edit("b");
    }),
];

#[cfg(test)]
mod tests {
    use super::*;
    use crate::protocol::{Note, Out};

    fn note(id: &str, text: &str) -> Note {
        Note { id: id.into(), text: text.into(), stamp: "Aujourd’hui, 17:05".into() }
    }

    #[test]
    fn finishing_an_edit_emits_the_trimmed_text() {
        let mut notes = Notes::default();
        notes.set_items(vec![note("a", "Acheter du café")]);
        notes.begin_edit("a");
        assert_eq!(notes.editing.as_deref(), Some("a"));
        notes.edit.text = "  Acheter du thé  ".into();
        assert_eq!(notes.finish_edit(), Some(Out::NoteEdit { id: "a".into(), text: "Acheter du thé".into() }));
        assert_eq!(notes.editing, None);
    }

    #[test]
    fn an_empty_edit_changes_nothing() {
        let mut notes = Notes::default();
        notes.set_items(vec![note("a", "x")]);
        notes.begin_edit("a");
        notes.edit.text = "   ".into();
        assert_eq!(notes.finish_edit(), None);
    }

    #[test]
    fn editing_a_note_that_disappeared_is_dropped() {
        let mut notes = Notes::default();
        notes.set_items(vec![note("a", "x")]);
        notes.begin_edit("a");
        notes.set_items(vec![note("b", "y")]);
        assert_eq!(notes.editing, None);
    }
}
