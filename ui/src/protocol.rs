//! Messages between Nova (Python) and this UI: UTF-8 JSON, one object per line.

use std::collections::BTreeMap;
use std::io::Write;

use serde::{Deserialize, Serialize};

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

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct ModelEntry {
    pub key: String,
    pub label: String,
    pub available: bool,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Note {
    pub id: String,
    pub text: String,
    /// The date label Python formats ("Aujourd’hui, 17:05"); empty for legacy notes.
    #[serde(default)]
    pub stamp: String,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct AppsState {
    pub items: Vec<AppEntry>,
    pub open: bool,
    #[serde(default)]
    pub status: Option<Status>,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct AppEntry {
    pub name: String,
    pub path: String,
    #[serde(default)]
    pub exe: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Status {
    pub text: String,
    pub ok: bool,
}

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

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Section {
    pub title: String,
    pub fields: Vec<Field>,
    #[serde(default)]
    pub note: String,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Field {
    pub key: String,
    pub label: String,
    /// `bool`, `choice` or `text`.
    pub kind: String,
    pub value: Value,
    #[serde(default)]
    pub choices: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Deserialize, Serialize)]
#[serde(untagged)]
pub enum Value {
    Bool(bool),
    Text(String),
}

/// The Réunions window, as meetings.py's MeetingManager publishes it twice a second while shown.
/// `segments` and `summary` come only when they changed (and on open), so the editor is never reset while typed in.
#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
#[serde(default)]
pub struct MeetingsState {
    pub open: bool,
    pub recording: bool,
    pub busy: bool,
    pub probing: bool,
    pub status: String,
    pub summary_status: String,
    /// "microphone" / "system" → 0..100.
    pub levels: BTreeMap<String, f32>,
    pub items: Vec<MeetingItem>,
    pub selected: Option<String>,
    pub segment: Option<String>,
    pub tab: usize,
    pub summary_rev: u64,
    pub readonly: bool,
    pub segments: Option<Vec<Segment>>,
    pub summary: Option<String>,
    /// The dialog on top of meetings.py's stack, drawn as a card over the window; Python checks every answer.
    pub dialog: Option<Dialog>,
    /// File extensions (no dot) the import accepts, for the native file dialog.
    pub import_types: Vec<String>,
}

/// One meeting dialog; `kind` says which fields matter (message, confirm, name, preflight, edit, translate,
/// approve, translation).
#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
#[serde(default)]
pub struct Dialog {
    pub id: String,
    pub kind: String,
    pub title: String,
    pub text: String,
    pub body: String,
    pub ok: String,
    pub danger: bool,
    pub stop: String,
    pub name: String,
    pub microphones: Vec<String>,
    pub outputs: Vec<String>,
    pub microphone: String,
    pub output: String,
    pub status: String,
    pub live_minutes: bool,
    pub speakers: Vec<Choice>,
    pub speaker: String,
    pub duplicate: bool,
    pub languages: Vec<String>,
    pub last: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
#[serde(default)]
pub struct Choice {
    pub key: String,
    pub label: String,
}

#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
pub struct MeetingItem {
    pub id: String,
    pub title: String,
    pub state: String,
}

#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
pub struct Segment {
    pub id: String,
    pub when: String,
    pub speaker: String,
    pub text: String,
}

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

/// A line Nova sent, or `None` for anything unreadable: a bad line is skipped, never fatal.
pub fn parse_line(line: &str) -> Option<In> {
    serde_json::from_str(line).ok()
}

/// Writes one event line and flushes, under the stdout lock so lines never interleave.
pub fn emit(out: &Out) {
    let Ok(line) = serde_json::to_string(out) else { return };
    // Events follow a click here; let Nova bring the tkinter dialog it may open (consent, approval) to the front.
    #[cfg(windows)]
    // SAFETY: a plain Win32 call without pointers; failure only means Windows keeps its foreground rules.
    unsafe {
        let _ = windows::Win32::UI::WindowsAndMessaging::AllowSetForegroundWindow(windows::Win32::UI::WindowsAndMessaging::ASFW_ANY);
    }
    let mut stdout = std::io::stdout().lock();
    let _ = writeln!(stdout, "{line}");
    let _ = stdout.flush();
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_pill_text() {
        assert_eq!(parse_line(r#"{"t":"pill.text","text":"Bonjour"}"#), Some(In::PillText { text: "Bonjour".into() }));
    }

    #[test]
    fn parses_pill_config() {
        assert_eq!(parse_line(r#"{"t":"pill.config","width":260}"#), Some(In::PillConfig { width: 260.0 }));
    }

    #[test]
    fn parses_accented_text() {
        let line = serde_json::json!({"t": "pill.text", "text": "dictée, ça marche 🎙"}).to_string();
        assert_eq!(parse_line(&line), Some(In::PillText { text: "dictée, ça marche 🎙".into() }));
    }

    #[test]
    fn parses_tray_state() {
        let line = r#"{"t":"tray","listening":true,"paused":false,"busy":null,"model":"nano",
            "models":[{"key":"parakeet","label":"Parakeet","available":true},
                      {"key":"2.0","label":"Cohere Transcribe 2.0","available":false}],"startup":null}"#
            .replace('\n', "");
        let Some(In::Tray(state)) = parse_line(&line) else { panic!("not a tray message") };
        assert!(state.listening && !state.paused);
        assert_eq!((state.busy, state.model.as_str(), state.startup), (None, "nano", None));
        assert_eq!(state.models[1], ModelEntry { key: "2.0".into(), label: "Cohere Transcribe 2.0".into(), available: false });
    }

    #[test]
    fn parses_note_without_dates() {
        let Some(In::Notes { items, open }) = parse_line(r#"{"t":"notes","items":[{"id":"a","text":"x"}],"open":false}"#)
        else {
            panic!("not a notes message")
        };
        assert!(!open);
        assert_eq!(items[0].stamp, "");
    }

    #[test]
    fn skips_garbage() {
        assert_eq!(parse_line("not json"), None);
        assert_eq!(parse_line(r#"{"t":"nope"}"#), None);
    }

    #[test]
    fn parses_settings_status_only() {
        let Some(In::Settings(state)) = parse_line(r#"{"t":"settings","status":{"text":"ok","ok":true},"has_key":true}"#) else {
            panic!("not a settings message")
        };
        assert!(state.sections.is_empty() && !state.open);
        assert_eq!(state.has_key, Some(true));
    }

    #[test]
    fn serializes_settings_save_without_assistant_key() {
        let out = Out::SettingsSave { values: BTreeMap::new(), api_key: None, startup: None, assistant_key: None };
        let json: serde_json::Value = serde_json::from_str(&serde_json::to_string(&out).unwrap()).unwrap();
        assert_eq!(json["e"], "settings.save");
        assert!(json.get("assistant_key").is_none());
    }

    #[test]
    fn parses_the_tab_to_open() {
        let Some(In::Settings(state)) = parse_line(r#"{"t":"settings","tab":"Assistant","assistant_has_key":false}"#) else {
            panic!("not a settings message")
        };
        assert_eq!((state.tab.as_deref(), state.assistant_has_key), (Some("Assistant"), Some(false)));
    }
}
