use rune::TextEdit;

use super::notes::Notes;

impl Notes {
    pub fn begin_edit(&mut self, id: &str) {
        if let Some(note) = self.items.iter().find(|n| n.id == id) {
            self.edit = TextEdit::new(note.text.clone());
            self.edit.focused = true;
            self.editing = Some(id.to_string());
        }
    }
}
