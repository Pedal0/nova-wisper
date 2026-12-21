use serde::Deserialize;

use super::model_entry::ModelEntry;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct TrayState {
    pub listening: bool,
    pub paused: bool,
    pub busy: Option<String>,
    pub model: String,
    pub models: Vec<ModelEntry>,
    pub startup: Option<bool>,
    #[serde(default)]
    pub recording: bool,
    #[serde(default)]
    pub meeting_busy: bool,
}
