use crate::protocol::Out;

use super::notes::Notes;

impl Notes {
    /// The edit to send to Nova; `None` when cancelled or left empty.
    pub fn finish_edit(&mut self) -> Option<Out> {
        let id = self.editing.take()?;
        let text = self.edit.text.trim().to_string();
        (!text.is_empty()).then_some(Out::NoteEdit { id, text })
    }
}
