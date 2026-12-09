//! Messages between Nova (Python) and this UI: UTF-8 JSON, one object per line.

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
    #[serde(rename = "tray")]
    Tray(TrayState),
    #[serde(rename = "notes")]
    Notes { items: Vec<Note>, open: bool },
    #[serde(rename = "apps")]
    Apps(AppsState),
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
    #[serde(default)]
    pub created_at: String,
    #[serde(default)]
    pub edited_at: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct AppsState {
    pub items: Vec<AppEntry>,
    pub llm: Llm,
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
pub struct Llm {
    pub base_url: String,
    pub model: String,
    pub has_key: bool,
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Status {
    pub text: String,
    pub ok: bool,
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
    #[serde(rename = "llm.save")]
    LlmSave {
        base_url: String,
        model: String,
        #[serde(skip_serializing_if = "Option::is_none")]
        api_key: Option<String>,
    },
}

/// A line Nova sent, or `None` for anything unreadable: a bad line is skipped, never fatal.
pub fn parse_line(line: &str) -> Option<In> {
    serde_json::from_str(line).ok()
}

/// Writes one event line and flushes, under the stdout lock so lines never interleave.
pub fn emit(out: &Out) {
    let Ok(line) = serde_json::to_string(out) else { return };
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
        assert_eq!((items[0].created_at.as_str(), items[0].edited_at.clone()), ("", None));
    }

    #[test]
    fn skips_garbage() {
        assert_eq!(parse_line("not json"), None);
        assert_eq!(parse_line(r#"{"t":"nope"}"#), None);
    }

    #[test]
    fn serializes_llm_save_without_key() {
        let out = Out::LlmSave { base_url: "http://localhost:11434/v1".into(), model: "qwen3:8b".into(), api_key: None };
        let json: serde_json::Value = serde_json::from_str(&serde_json::to_string(&out).unwrap()).unwrap();
        assert_eq!(json["e"], "llm.save");
        assert!(json.get("api_key").is_none());
    }
}
