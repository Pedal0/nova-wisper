use crate::protocol::Note;

use super::notes::Notes;

pub(super) fn sample() -> Notes {
    let note = |id: &str, stamp: &str, text: &str| Note { id: id.into(), text: text.into(), stamp: stamp.into() };
    let mut notes = Notes::default();
    notes.set_items(vec![
        note("a", "Aujourd’hui, 21:42", "Appeler le garage pour le contrôle technique avant vendredi."),
        note("b", "Aujourd’hui, 18:05", "Refaire les fenêtres de Nova avec Rune, en gardant la bulle d’origine."),
        note("c", "Hier, 09:12", "Acheter du café et des piles AA."),
    ]);
    notes
}
