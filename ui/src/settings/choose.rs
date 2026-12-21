use super::draft::Draft;
use super::settings::Settings;

impl Settings {
    pub fn choose(&mut self, key: &str, value: &str) {
        if let Some(Draft::Choice(current)) = self.drafts.get_mut(key) {
            *current = value.to_string();
        }
    }
}
