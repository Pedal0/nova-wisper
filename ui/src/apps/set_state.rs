use std::path::Path;

use rune::Pixels;

use crate::protocol::AppsState;
use crate::win_icons::exe_icon_rgba;

use super::apps::Apps;

impl Apps {
    pub fn set_state(&mut self, state: AppsState) {
        for app in &state.items {
            self.icons.entry(app.path.clone()).or_insert_with(|| {
                exe_icon_rgba(Path::new(&app.path), 32).map(|(w, h, rgba)| Pixels::from_rgba(w, h, rgba))
            });
        }
        self.items = state.items;
        self.status = state.status;
    }
}
