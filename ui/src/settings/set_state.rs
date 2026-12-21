use rune::TextEdit;

use crate::protocol::{SettingsState, Value};

use super::draft::Draft;
use super::settings::Settings;

impl Settings {
    pub fn set_state(&mut self, state: SettingsState) {
        if let Some(has_key) = state.has_key {
            self.has_key = has_key;
            self.api_key = TextEdit::new("");
            self.remove_key = false;
        }
        if let Some(has_key) = state.assistant_has_key {
            self.assistant_has_key = has_key;
            self.assistant_key = TextEdit::new("");
        }
        self.status = state.status;
        if state.sections.is_empty() {
            return; // a save's outcome: the drafts stay as typed
        }
        self.drafts = state.sections.iter().flat_map(|s| &s.fields).map(|f| {
            let draft = match (&f.value, f.kind.as_str()) {
                (Value::Bool(on), _) => Draft::Bool(*on),
                (Value::Text(v), "choice") => Draft::Choice(v.clone()),
                (Value::Text(v), _) => Draft::Text(TextEdit::new(v.clone())),
            };
            (f.key.clone(), draft)
        }).collect();
        self.sections = state.sections;
        self.startup = state.startup;
        self.tab = self.tab.min(self.sections.len().saturating_sub(1));
        if let Some(i) = state.tab.and_then(|title| self.sections.iter().position(|s| s.title == title)) {
            self.tab = i;
        }
    }
}
