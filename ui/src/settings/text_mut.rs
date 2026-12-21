use rune::TextEdit;

use super::draft::Draft;
use super::settings::Settings;

impl Settings {
    pub fn text_mut(&mut self, key: &str) -> &mut TextEdit {
        match self.drafts.get_mut(key) {
            Some(Draft::Text(edit)) => edit,
            _ => unreachable!("text fields come from the same sections as their drafts"),
        }
    }
}
