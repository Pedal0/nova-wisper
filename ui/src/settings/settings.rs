use std::collections::HashMap;

use rune::TextEdit;

use crate::protocol::{Section, Status};

use super::draft::Draft;

#[derive(Default)]
pub struct Settings {
    pub sections: Vec<Section>,
    pub tab: usize,
    pub drafts: HashMap<String, Draft>,
    pub has_key: bool,
    pub api_key: TextEdit,
    pub remove_key: bool,
    pub assistant_has_key: bool,
    pub assistant_key: TextEdit,
    pub startup: Option<bool>,
    pub status: Option<Status>,
    /// The tab bar's glass drop, sliding to `tab`.
    pub drop: crate::lens::TabDrop,
}
