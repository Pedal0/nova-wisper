use rune::{El, FileDialogOptions, TextEdit, col, row};

use crate::protocol::{Out, emit};
use crate::theme;
use crate::widgets::{button, switch};

use super::input::input;
use super::line::line;
use super::settings::Settings;

/// What a tab holds beyond its fields: the buttons of src/wisper/settings/ and the API key.
pub(super) fn extras(s: &Settings, title: &str) -> Option<El> {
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
