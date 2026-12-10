//! The tray icon and its native menu, rebuilt from each `tray` state Nova sends.
//! The menu is the native Windows one: it cannot take the glass look.

pub use rune::TrayItem;
use rune::{Tray, TrayEvent, TrayIcon, TraySpec};

use crate::protocol::{Out, TrayState, emit};

/// The menu for one state. Ids go back to Nova verbatim in `{"e":"tray","id":...}`.
pub fn menu(state: &TrayState) -> Vec<TrayItem> {
    let idle = state.busy.is_none();
    let pause_label = match state.busy.as_deref() {
        Some("pausing") => "Mise en pause…",
        Some("resuming") => "Reprise…",
        Some(_) => "Chargement du modèle…",
        None if state.paused => "Reprendre",
        None => "Mettre en pause (libère la mémoire)",
    };
    let models = state
        .models
        .iter()
        .map(|m| {
            let label = if m.available { m.label.clone() } else { format!("{} (non installé)", m.label) };
            TrayItem::check(format!("model:{}", m.key), label, m.key == state.model).enabled(idle && m.available)
        })
        .collect::<Vec<_>>();
    let listening = if state.meeting_busy {
        "Dictée suspendue · réunion"
    } else if state.listening {
        "Écoute : activée"
    } else {
        "Écoute : désactivée"
    };
    let record = if state.recording { "Arrêter l’enregistrement" } else { "Enregistrer une réunion" };
    let mut items = vec![
        TrayItem::action("listening", listening),
        TrayItem::submenu("Modèle", models),
        TrayItem::Separator,
        TrayItem::action("record", record).enabled(state.recording || !state.meeting_busy),
        TrayItem::action("meetings", "Réunions enregistrées"),
        TrayItem::action("settings", "Paramètres"),
        TrayItem::action("notes", "Notes"),
        TrayItem::action("apps", "Applications"),
        TrayItem::Separator,
        TrayItem::action("pause", pause_label).enabled(idle),
    ];
    if let Some(on) = state.startup {
        items.push(TrayItem::check("startup", "Démarrer avec Windows", on));
    }
    items.push(TrayItem::Separator);
    items.push(TrayItem::action("quit", "Quitter"));
    items
}

/// The tkinter tray's disc, blue, or red while a meeting records; 32×32 straight RGBA.
pub fn icon(recording: bool) -> TrayIcon {
    let n = 32usize;
    let mut px = vec![0u8; n * n * 4];
    let disc = if recording { [220, 65, 65, 255] } else { [80, 140, 255, 255] };
    for y in 0..n {
        for x in 0..n {
            let (dx, dy) = (x as f32 - 15.5, y as f32 - 15.5);
            let d = (dx * dx + dy * dy).sqrt();
            let rgba = if (dx * dx + (dy + 2.0) * (dy + 2.0)).sqrt() < 5.0 {
                [255, 255, 255, 210]
            } else if d < 13.0 {
                disc
            } else {
                continue;
            };
            px[(y * n + x) * 4..][..4].copy_from_slice(&rgba);
        }
    }
    TrayIcon::rgba(32, 32, px)
}

/// The tray icon; until Nova's first state arrives it only offers "Quitter".
pub fn create() -> Option<Tray> {
    let tray = Tray::new(TraySpec::new("nova", "Nova", icon(false)), |event| {
        if let TrayEvent::Menu(id) = event {
            emit(&Out::Tray { id });
        }
    });
    match tray {
        Ok(tray) => {
            tray.set_tooltip("Nova");
            tray.set_menu(vec![TrayItem::action("quit", "Quitter")]);
            Some(tray)
        }
        Err(err) => {
            eprintln!("nova-ui: tray unavailable: {err:?}");
            None
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::protocol::{ModelEntry, TrayState};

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
}
