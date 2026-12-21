use crate::protocol::TrayState;

use super::TrayItem;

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
