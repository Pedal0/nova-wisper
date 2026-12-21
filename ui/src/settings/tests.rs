use rune::TextEdit;

use crate::protocol::{Field, Out, Section, SettingsState, Status, Value};

use super::sample::sample;
use super::settings::Settings;

fn state() -> SettingsState {
    let field = |key: &str, kind: &str, value: Value, choices: &[&str]| Field {
        key: key.into(),
        label: key.into(),
        kind: kind.into(),
        value,
        choices: choices.iter().map(|c| c.to_string()).collect(),
    };
    SettingsState {
        sections: vec![Section {
            title: "Dictée".into(),
            fields: vec![
                field("live_preview", "bool", Value::Bool(true), &[]),
                field("backend", "choice", Value::Text("parakeet".into()), &["cohere", "parakeet"]),
                field("num_threads", "text", Value::Text("4".into()), &[]),
            ],
            note: String::new(),
        }],
        has_key: Some(false),
        assistant_has_key: None,
        tab: None,
        startup: Some(false),
        open: true,
        status: None,
    }
}

#[test]
fn edits_travel_back_as_values() {
    let mut s = Settings::default();
    s.set_state(state());
    s.toggle("live_preview");
    s.choose("backend", "cohere");
    *s.text_mut("num_threads") = TextEdit::new(" 8 ");
    s.startup = Some(true);
    let Out::SettingsSave { values, api_key, startup, .. } = s.finish() else { panic!("not a save") };
    assert_eq!(values["live_preview"], Value::Bool(false));
    assert_eq!(values["backend"], Value::Text("cohere".into()));
    assert_eq!(values["num_threads"], Value::Text("8".into()));
    assert_eq!((api_key, startup), (None, Some(true)));
}

#[test]
fn a_status_keeps_the_drafts_and_clears_the_key() {
    let mut s = Settings::default();
    s.set_state(state());
    *s.text_mut("num_threads") = TextEdit::new("huit");
    s.api_key = TextEdit::new("sk-new");
    s.set_state(SettingsState {
        sections: vec![],
        has_key: Some(true),
        assistant_has_key: None,
        tab: None,
        startup: None,
        open: false,
        status: Some(Status { text: "Enregistré.".into(), ok: true }),
    });
    assert_eq!(s.text_mut("num_threads").text, "huit");
    assert!(s.has_key && s.api_key.text.is_empty() && s.startup == Some(false));
}

#[test]
fn a_new_key_or_a_removal_is_sent() {
    let mut s = Settings::default();
    s.set_state(state());
    s.api_key = TextEdit::new(" sk-new ");
    assert!(matches!(s.finish(), Out::SettingsSave { api_key: Some(k), .. } if k == "sk-new"));
    s.remove_key = true;
    assert!(matches!(s.finish(), Out::SettingsSave { api_key: Some(k), .. } if k.is_empty()));
}

#[test]
fn the_sample_has_every_tab() {
    assert_eq!(sample().sections.len(), 5);
}

#[test]
fn opens_on_the_asked_tab_and_sends_a_new_assistant_key_only() {
    let mut s = Settings::default();
    let mut asked = state();
    asked.sections.push(Section { title: "Assistant".into(), fields: vec![], note: String::new() });
    asked.tab = Some("Assistant".into());
    asked.assistant_has_key = Some(true);
    s.set_state(asked);
    assert_eq!(s.tab, 1);
    assert!(s.assistant_has_key);
    assert!(matches!(s.finish(), Out::SettingsSave { assistant_key: None, .. }));  // empty keeps the stored key
    s.assistant_key = TextEdit::new(" sk-or-new ");
    assert!(matches!(s.finish(), Out::SettingsSave { assistant_key: Some(k), .. } if k == "sk-or-new"));
}
