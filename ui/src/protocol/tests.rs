use std::collections::BTreeMap;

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
