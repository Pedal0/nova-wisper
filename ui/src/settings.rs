//! The Paramètres window: Python sends its tabs and fields (settings.py stays the one list of them),
//! this window edits drafts and sends them all back; Python converts, validates and answers with a status.

use std::collections::{BTreeMap, HashMap};

use rune::{Color, Cx, El, FileDialogOptions, ScrollSpec, TextEdit, Tx, col, el, row, text, text_input};

use crate::notes::button;
use crate::protocol::{Out, Section, SettingsState, Status, Value, emit};
use crate::theme;

const HINT: &str = "Réunions/API : prochaine utilisation. Dictée/raccourci : redémarrer Nova.";

pub enum Draft {
    Bool(bool),
    Choice(String),
    Text(TextEdit),
}

#[derive(Default)]
pub struct Settings {
    pub sections: Vec<Section>,
    pub tab: usize,
    pub drafts: HashMap<String, Draft>,
    pub has_key: bool,
    pub api_key: TextEdit,
    pub remove_key: bool,
    pub assistant_has_key: bool,
    pub assistant_key: TextEdit,
    pub startup: Option<bool>,
    pub status: Option<Status>,
}

impl Settings {
    pub fn set_state(&mut self, state: SettingsState) {
        if let Some(has_key) = state.has_key {
            self.has_key = has_key;
            self.api_key = TextEdit::new("");
            self.remove_key = false;
        }
        if let Some(has_key) = state.assistant_has_key {
            self.assistant_has_key = has_key;
            self.assistant_key = TextEdit::new("");
        }
        self.status = state.status;
        if state.sections.is_empty() {
            return; // a save's outcome: the drafts stay as typed
        }
        self.drafts = state.sections.iter().flat_map(|s| &s.fields).map(|f| {
            let draft = match (&f.value, f.kind.as_str()) {
                (Value::Bool(on), _) => Draft::Bool(*on),
                (Value::Text(v), "choice") => Draft::Choice(v.clone()),
                (Value::Text(v), _) => Draft::Text(TextEdit::new(v.clone())),
            };
            (f.key.clone(), draft)
        }).collect();
        self.sections = state.sections;
        self.startup = state.startup;
        self.tab = self.tab.min(self.sections.len().saturating_sub(1));
        if let Some(i) = state.tab.and_then(|title| self.sections.iter().position(|s| s.title == title)) {
            self.tab = i;
        }
    }

    pub fn toggle(&mut self, key: &str) {
        if let Some(Draft::Bool(on)) = self.drafts.get_mut(key) {
            *on = !*on;
        }
    }

    pub fn choose(&mut self, key: &str, value: &str) {
        if let Some(Draft::Choice(current)) = self.drafts.get_mut(key) {
            *current = value.to_string();
        }
    }

    pub fn text_mut(&mut self, key: &str) -> &mut TextEdit {
        match self.drafts.get_mut(key) {
            Some(Draft::Text(edit)) => edit,
            _ => unreachable!("text fields come from the same sections as their drafts"),
        }
    }

    pub fn finish(&self) -> Out {
        let values = self.drafts.iter().map(|(key, draft)| {
            let value = match draft {
                Draft::Bool(on) => Value::Bool(*on),
                Draft::Choice(v) => Value::Text(v.clone()),
                Draft::Text(edit) => Value::Text(edit.text.trim().to_string()),
            };
            (key.clone(), value)
        }).collect::<BTreeMap<_, _>>();
        let typed = self.api_key.text.trim();
        let api_key = if self.remove_key { Some(String::new()) } else { (!typed.is_empty()).then(|| typed.to_string()) };
        let assistant = self.assistant_key.text.trim();
        let assistant_key = (!assistant.is_empty()).then(|| assistant.to_string());
        Out::SettingsSave { values, api_key, startup: self.startup, assistant_key }
    }
}

/// Labels for the values settings.py stores in English.
fn choice_label(value: &str) -> String {
    match value {
        "cohere" => "Cohere",
        "parakeet" => "Parakeet",
        "nano" => "Nano",
        "clean" => "Nettoyé",
        "verbatim" => "Verbatim",
        "cpu" => "CPU",
        "cuda" => "CUDA (GPU)",
        other => other,
    }
    .to_string()
}

pub fn switch<S: 'static>(on: bool, label: &str, f: impl Fn(&mut S, &mut Tx) + 'static) -> El {
    let knob = el().size(16.0, 16.0).radius(8.0).fill(Color::WHITE);
    let track = row().w(36.0).h(20.0).px(2.0).radius(10.0).center_y()
        .fill(if on { theme::action() } else { theme::panel_hover() })
        .role("switch").label(label.to_string()).on_press_tx(f);
    if on { track.justify_end().child(knob) } else { track.child(knob) }
}

fn segmented(key: &str, current: &str, choices: &[String]) -> El {
    row().gap(2.0).padding(2.0).radius(theme::R_CONTROL).fill(theme::ground())
        .children(choices.iter().map(|choice| {
            let selected = choice == current;
            let (key, value) = (key.to_string(), choice.clone());
            let item = row().h(26.0).px(10.0).center_y().radius(6.0)
                .role("radio").label(choice_label(choice))
                .children(selected.then(|| theme::indicator(format!("choice-{key}"), 6.0, theme::selection())))
                .child(text(choice_label(choice)).key("label").font(theme::meta()).color(if selected { theme::ink() } else { theme::muted() }))
                .on_press_tx(move |s: &mut Settings, _| s.choose(&key, &value));
            if selected { item } else { item.hover_fill(theme::panel_hover()) }
        }))
}

fn input(edit: &TextEdit, route: impl for<'a> Fn(&'a mut Settings) -> &'a mut TextEdit + 'static) -> El {
    text_input(edit, theme::meta()).single_line().on_edit(route)
        .px(10.0).py(6.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink()).grow(1.0)
}

fn line(label: &str, control: El) -> El {
    row().w_full().gap(16.0).py(7.0).center_y()
        .child(text(label.to_string()).font(theme::body()).color(theme::ink()).wrap().w(230.0))
        // A row, so switches and choices keep their own width while inputs grow.
        .child(row().grow(1.0).min_w(0.0).child(control))
}

fn field_line(s: &Settings, key: &str, label: &str, choices: &[String]) -> El {
    let control = match s.drafts.get(key) {
        Some(Draft::Bool(on)) => {
            let k = key.to_string();
            switch(*on, label, move |s: &mut Settings, _| s.toggle(&k))
        }
        Some(Draft::Choice(current)) => segmented(key, current, choices),
        Some(Draft::Text(edit)) => {
            let k = key.to_string();
            input(edit, move |s: &mut Settings| s.text_mut(&k))
        }
        None => el(),
    };
    line(label, control)
}

/// What a tab holds beyond its fields: settings.py's buttons and the API key.
fn extras(s: &Settings, title: &str) -> Option<El> {
    match title {
        "Général" => {
            let mut c = col().w_full();
            if let Some(on) = s.startup {
                c = c.child(line("Démarrer avec Windows", switch(on, "Démarrer avec Windows", |s: &mut Settings, _| {
                    s.startup = s.startup.map(|on| !on);
                })));
            }
            Some(c.child(row().gap(8.0).pt(6.0)
                .child(button("Notes", false, |_: &mut Settings, _| emit(&Out::Tray { id: "notes".into() })))
                .child(button("Applications", false, |_: &mut Settings, _| emit(&Out::Tray { id: "apps".into() })))))
        }
        "Réunions" => Some(row().pt(6.0).child(button("Choisir le dossier…", false, |_: &mut Settings, tx| {
            let options = FileDialogOptions { title: "Dossier des réunions".into(), ..FileDialogOptions::new() };
            tx.open_folder(options, |s: &mut Settings, result, _| {
                if let Ok(Some(path)) = result {
                    *s.text_mut("meeting_directory") = TextEdit::new(path.to_string_lossy().into_owned());
                }
            });
        }))),
        "Compte rendu" => {
            let hint = match (s.has_key, s.remove_key) {
                (_, true) => "sera retirée à l’enregistrement",
                (true, false) => "enregistrée · vide = inchangée",
                (false, false) => "aucune",
            };
            let key = input(&s.api_key, |s: &mut Settings| &mut s.api_key).placeholder(hint.to_string(), theme::muted()).secure();
            let mut control = row().grow(1.0).gap(8.0).center_y().child(key);
            if s.has_key && !s.remove_key {
                control = control.child(button("Retirer", false, |s: &mut Settings, _| s.remove_key = true));
            }
            Some(line("Clé API (protégée par Windows)", control))
        }
        "Assistant" => {
            let hint = if s.assistant_has_key { "enregistrée · vide = inchangée" } else { "aucune" };
            let key = input(&s.assistant_key, |s: &mut Settings| &mut s.assistant_key).placeholder(hint.to_string(), theme::muted()).secure();
            Some(line("Clé API", key))
        }
        _ => None,
    }
}

pub fn view(s: &Settings, _: &mut Cx<Settings>) -> El {
    let tabs = row().w_full().px(12.0).pt(12.0).pb(8.0).gap(4.0)
        .children(s.sections.iter().enumerate().map(|(i, section)| {
            let selected = i == s.tab;
            let tab = row().key(format!("tab-{i}")).h(30.0).px(12.0).center_y().radius(theme::R_CONTROL)
                .role("tab").label(section.title.clone())
                .children(selected.then(|| theme::indicator("settings-tab", theme::R_CONTROL, theme::panel_hover())))
                .children(selected.then(|| crate::lens::lens("settings-tab-lens", theme::R_CONTROL)))
                .child(text(section.title.clone()).key("label").font(theme::button()).color(if selected { theme::ink() } else { theme::muted() }))
                .on_press_tx(move |s: &mut Settings, _| s.tab = i);
            if selected { tab } else { tab.hover_fill(theme::panel_hover()) }
        }));
    let mut page = col().w_full().px(12.0).pb(12.0).gap(12.0);
    if let Some(section) = s.sections.get(s.tab) {
        let mut card = col().w_full().px(14.0).py(6.0).radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
            .children(section.fields.iter().map(|f| field_line(s, &f.key, &f.label, &f.choices)));
        if let Some(extra) = extras(s, &section.title) {
            card = card.child(extra.pb(8.0));
        }
        page = page.child(card);
        if !section.note.is_empty() {
            page = page.child(text(section.note.clone()).font(theme::meta()).color(theme::muted()).wrap().w_full().px(4.0));
        }
    }
    let (message, ok) = s.status.as_ref().map_or((HINT.to_string(), true), |st| (st.text.clone(), st.ok));
    let footer = row().w_full().px(16.0).py(10.0).gap(12.0).center_y().border_sides([1.0, 0.0, 0.0, 0.0], theme::hairline())
        .child(text(message).font(theme::meta()).color(if ok { theme::muted() } else { theme::danger() }).wrap().grow(1.0).min_w(0.0))
        .child(button("Enregistrer", true, |s: &mut Settings, _| emit(&s.finish())));
    theme::glass_window(col().w_full().h_full())
        .child(tabs)
        .child(page.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0))
        .child(footer)
}

fn sample() -> Settings {
    let mut s = Settings::default();
    s.set_state(serde_json::from_str(include_str!("settings_sample.json")).expect("the sample matches the protocol"));
    s
}

pub const PREVIEW_SCENES: &[(&str, fn(&mut Settings))] = &[
    ("settings-general", |s| *s = sample()),
    ("settings-dictee", |s| {
        *s = sample();
        s.tab = 1;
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

#[cfg(test)]
mod tests {
    use super::*;
    use crate::protocol::Field;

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
}
