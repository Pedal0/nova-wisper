use crate::protocol::Note;

use super::notes::Notes;

impl Notes {
    pub fn set_items(&mut self, items: Vec<Note>) {
        if self.editing.as_ref().is_some_and(|id| !items.iter().any(|n| &n.id == id)) {
            self.editing = None;
        }
        self.items = items;
    }
}
