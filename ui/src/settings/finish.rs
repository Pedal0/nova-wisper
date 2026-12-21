use std::collections::BTreeMap;

use crate::protocol::{Out, Value};

use super::draft::Draft;
use super::settings::Settings;

impl Settings {
    pub fn finish(&self) -> Out {
        let values = self.drafts.iter().map(|(key, draft)| {
            let value = match draft {
                Draft::Bool(on) => Value::Bool(*on),
                Draft::Choice(v) => Value::Text(v.clone()),
                Draft::Text(edit) => Value::Text(edit.text.trim().to_string()),
            };
            (key.clone(), value)
        }).collect::<BTreeMap<_, _>>();
        let typed = self.api_key.text.trim();
        let api_key = if self.remove_key { Some(String::new()) } else { (!typed.is_empty()).then(|| typed.to_string()) };
        let assistant = self.assistant_key.text.trim();
        let assistant_key = (!assistant.is_empty()).then(|| assistant.to_string());
        Out::SettingsSave { values, api_key, startup: self.startup, assistant_key }
    }
}
