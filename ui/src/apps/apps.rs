use std::collections::HashMap;

use rune::Pixels;

use crate::protocol::{AppEntry, Status};

use super::adding::Adding;

pub struct Apps {
    pub items: Vec<AppEntry>,
    pub status: Option<Status>,
    pub adding: Option<Adding>,
    pub(super) hovered: Option<String>,
    /// Real icons by path, read once from each executable.
    pub(super) icons: HashMap<String, Option<Pixels>>,
}
