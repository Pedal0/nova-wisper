use crate::protocol::{SettingsState, Status};

use super::sample::sample;
use super::settings::Settings;

pub(super) const HINT: &str = "Réunions/API : prochaine utilisation. Dictée/raccourci : redémarrer Nova.";

pub const PREVIEW_SCENES: &[(&str, fn(&mut Settings))] = &[
    ("settings-general", |s| *s = sample()),
    ("settings-dictee", |s| {
        *s = sample();
        s.tab = 1;
    }),
    // The tab drop on its way from Dictée to Réunions, stretched between the two bubbles.
    ("settings-drop", |s| {
        *s = sample();
        s.tab = 2;
        s.drop.at = Some(1.45);
    }),
    ("settings-compte-rendu", |s| {
        *s = sample();
        s.tab = 4;
        s.has_key = true;
    }),
    ("settings-error", |s| {
        *s = sample();
        s.tab = 3;
        s.status = Some(Status { text: "Threads CPU : valeur invalide « huit ».".into(), ok: false });
    }),
    ("settings-assistant", |s| {
        let mut state: SettingsState = serde_json::from_str(include_str!("settings_sample.json")).expect("the sample matches the protocol");
        state.sections.push(serde_json::from_value(serde_json::json!({
            "title": "Assistant",
            "note": "Comprend « nova ouvre … » / « nova ferme … » et choisit l’application. HTTPS obligatoire, sauf pour un serveur local (Ollama, LM Studio…), qui accepte n’importe quelle clé.",
            "fields": [
                {"key": "assistant_base_url", "label": "URL API compatible OpenAI (…/v1)", "kind": "text", "value": "https://openrouter.ai/api/v1", "choices": []},
                {"key": "assistant_model", "label": "Identifiant du modèle", "kind": "text", "value": "inception/mercury-2.5", "choices": []}
            ]
        })).expect("an Assistant section"));
        (state.tab, state.assistant_has_key) = (Some("Assistant".into()), Some(true));
        *s = Settings::default();
        s.set_state(state);
    }),
];
