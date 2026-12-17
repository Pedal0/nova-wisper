use serde::Deserialize;

use super::apps_state::AppsState;
use super::meetings_state::MeetingsState;
use super::note::Note;
use super::settings_state::SettingsState;
use super::tray_state::TrayState;

/// Python → UI, tagged by `"t"`.
#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(tag = "t")]
pub enum In {
    #[serde(rename = "pill.show")]
    PillShow,
    #[serde(rename = "pill.hide")]
    PillHide,
    #[serde(rename = "pill.text")]
    PillText { text: String },
    #[serde(rename = "pill.flash")]
    PillFlash { text: String, ms: u64 },
    #[serde(rename = "pill.config")]
    PillConfig { width: f32 },
    /// A dictation stage after release: processing, final (with the final text), inserting, inserted.
    #[serde(rename = "pill.phase")]
    PillPhase {
        phase: String,
        #[serde(default)]
        text: Option<String>,
    },
    #[serde(rename = "tray")]
    Tray(TrayState),
    #[serde(rename = "notes")]
    Notes { items: Vec<Note>, open: bool },
    #[serde(rename = "apps")]
    Apps(AppsState),
    #[serde(rename = "settings")]
    Settings(SettingsState),
    #[serde(rename = "meetings")]
    Meetings(MeetingsState),
    #[serde(rename = "quit")]
    Quit,
}
