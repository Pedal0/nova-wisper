use rune::TextEdit;

use crate::protocol::Note;

pub struct Notes {
    pub items: Vec<Note>,
    pub editing: Option<String>,
    pub edit: TextEdit,
    pub(super) hovered: Option<String>,
}
