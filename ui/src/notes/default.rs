use rune::TextEdit;

use super::notes::Notes;

impl Default for Notes {
    fn default() -> Self {
        Self { items: Vec::new(), editing: None, edit: TextEdit::new(""), hovered: None }
    }
}
