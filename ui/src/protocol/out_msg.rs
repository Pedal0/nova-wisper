use std::collections::BTreeMap;

use serde::Serialize;

use super::value::Value;

/// UI → Python, tagged by `"e"`.
#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(tag = "e")]
pub enum Out {
    #[serde(rename = "ready")]
    Ready,
    #[serde(rename = "tray")]
    Tray { id: String },
    #[serde(rename = "note.edit")]
    NoteEdit { id: String, text: String },
    #[serde(rename = "note.delete")]
    NoteDelete { id: String },
    #[serde(rename = "app.add")]
    AppAdd { name: String, path: String, exe: String },
    #[serde(rename = "app.remove")]
    AppRemove { name: String },
    /// Open the Paramètres window on the tab with this title.
    #[serde(rename = "settings.open")]
    SettingsOpen { tab: String },
    /// Every field as typed; Python converts and validates. `api_key`: absent keeps the stored key, empty removes it.
    #[serde(rename = "settings.save")]
    SettingsSave {
        values: BTreeMap<String, Value>,
        #[serde(skip_serializing_if = "Option::is_none")]
        api_key: Option<String>,
        #[serde(skip_serializing_if = "Option::is_none")]
        startup: Option<bool>,
        /// The command assistant's key, as `api_key`: absent keeps the stored one.
        #[serde(skip_serializing_if = "Option::is_none")]
        assistant_key: Option<String>,
    },
    #[serde(rename = "meeting.select")]
    MeetingSelect { id: String },
    #[serde(rename = "meeting.segment")]
    MeetingSegment { id: String },
    #[serde(rename = "meeting.tab")]
    MeetingTab { index: usize },
    /// The summary as typed, tagged with its meeting so a late edit never lands on another one.
    #[serde(rename = "meeting.summary")]
    MeetingSummary { id: String, text: String },
    /// A button: record, import, delete, resume, cancel, listen, edit, name, generate, save_summary, copy, export, translate, hide.
    #[serde(rename = "meeting.action")]
    MeetingAction { id: String },
    /// A dialog's answer, by the dialog's id; its fields depend on the dialog's kind.
    #[serde(rename = "meeting.dialog")]
    MeetingDialog { id: String, answer: serde_json::Value },
    /// A file picked in the native import dialog.
    #[serde(rename = "meeting.import")]
    MeetingImport { path: String },
    /// A destination picked in the native save dialog for the minutes' HTML.
    #[serde(rename = "meeting.export")]
    MeetingExport { path: String },
}
