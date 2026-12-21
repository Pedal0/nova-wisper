use std::collections::HashMap;

use super::apps::Apps;

impl Default for Apps {
    fn default() -> Self {
        Self {
            items: Vec::new(),
            status: None,
            adding: None,
            hovered: None,
            icons: HashMap::new(),
        }
    }
}
