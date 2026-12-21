use serde::Deserialize;

use super::choice::Choice;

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
