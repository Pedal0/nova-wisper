use crate::protocol::{ModelEntry, TrayState};

use super::{TrayItem, menu};

fn state() -> TrayState {
    TrayState {
        listening: true,
        paused: false,
        busy: None,
        model: "nano".into(),
        models: vec![
            ModelEntry { key: "parakeet".into(), label: "Parakeet (rapide, léger)".into(), available: true },
            ModelEntry { key: "2.0".into(), label: "Cohere Transcribe 2.0".into(), available: false },
        ],
        startup: None,
        recording: false,
        meeting_busy: false,
    }
}

fn find<'a>(items: &'a [TrayItem], id: &str) -> Option<&'a TrayItem> {
    items.iter().find_map(|item| match item {
        TrayItem::Action { id: i, .. } | TrayItem::Check { id: i, .. } if i == id => Some(item),
        TrayItem::Submenu { items, .. } => find(items, id),
        _ => None,
    })
}

#[test]
fn menu_labels_follow_state() {
    let menu = menu(&state());
    assert!(matches!(find(&menu, "listening"), Some(TrayItem::Action { label, .. }) if label == "Écoute : activée"));
    assert!(matches!(find(&menu, "pause"), Some(TrayItem::Action { label, enabled: true, .. }) if label == "Mettre en pause (libère la mémoire)"));
    assert!(matches!(find(&menu, "model:2.0"), Some(TrayItem::Check { label, enabled: false, checked: false, .. }) if label == "Cohere Transcribe 2.0 (non installé)"));
    assert!(matches!(find(&menu, "model:parakeet"), Some(TrayItem::Check { enabled: true, checked: false, .. })));
    assert!(find(&menu, "startup").is_none());
    assert!(find(&menu, "quit").is_some());
}

#[test]
fn meeting_items_follow_recording() {
    let idle = menu(&state());
    assert!(matches!(find(&idle, "record"), Some(TrayItem::Action { label, enabled: true, .. }) if label == "Enregistrer une réunion"));
    assert!(find(&idle, "settings").is_some() && find(&idle, "meetings").is_some());
    let recording = menu(&TrayState { recording: true, meeting_busy: true, ..state() });
    assert!(matches!(find(&recording, "record"), Some(TrayItem::Action { label, enabled: true, .. }) if label == "Arrêter l’enregistrement"));
    assert!(matches!(find(&recording, "listening"), Some(TrayItem::Action { label, .. }) if label == "Dictée suspendue · réunion"));
    let processing = menu(&TrayState { recording: false, meeting_busy: true, ..state() });
    assert!(matches!(find(&processing, "record"), Some(TrayItem::Action { enabled: false, .. })));
}

#[test]
fn busy_disables_pause_and_models() {
    let items = menu(&TrayState { busy: Some("pausing".into()), paused: false, startup: Some(true), ..state() });
    assert!(matches!(find(&items, "pause"), Some(TrayItem::Action { label, enabled: false, .. }) if label == "Mise en pause…"));
    assert!(matches!(find(&items, "model:parakeet"), Some(TrayItem::Check { enabled: false, .. })));
    assert!(matches!(find(&items, "startup"), Some(TrayItem::Check { checked: true, .. })));
    let resumed = menu(&TrayState { paused: true, ..state() });
    assert!(matches!(find(&resumed, "pause"), Some(TrayItem::Action { label, .. }) if label == "Reprendre"));
}
