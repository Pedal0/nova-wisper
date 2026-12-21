use serde::Deserialize;

use super::app_entry::AppEntry;
use super::status::Status;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct AppsState {
    pub items: Vec<AppEntry>,
    pub open: bool,
    #[serde(default)]
    pub status: Option<Status>,
}
