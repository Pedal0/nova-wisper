use crate::protocol::{Note, Out};

use super::notes::Notes;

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
