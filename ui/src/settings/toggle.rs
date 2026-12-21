use super::draft::Draft;
use super::settings::Settings;

impl Settings {
    pub fn toggle(&mut self, key: &str) {
        if let Some(Draft::Bool(on)) = self.drafts.get_mut(key) {
            *on = !*on;
        }
    }
}
