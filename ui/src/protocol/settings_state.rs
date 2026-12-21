use serde::Deserialize;

use super::section::Section;
use super::status::Status;

/// The Paramètres window. A message without sections only carries a save's outcome.
#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct SettingsState {
    #[serde(default)]
    pub sections: Vec<Section>,
    /// Whether an API key is stored; the key itself never comes here.
    #[serde(default)]
    pub has_key: Option<bool>,
    /// Whether the command assistant (Assistant tab, launcher.json) has a stored API key.
    #[serde(default)]
    pub assistant_has_key: Option<bool>,
    /// A section title to show first: the Applications window opens "Assistant".
    #[serde(default)]
    pub tab: Option<String>,
    /// `None` when the packaged exe is missing (dev runs): no startup switch then.
    #[serde(default)]
    pub startup: Option<bool>,
    #[serde(default)]
    pub open: bool,
    #[serde(default)]
    pub status: Option<Status>,
}
