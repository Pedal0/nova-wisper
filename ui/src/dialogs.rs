//! The Réunions window's dialogs, drawn as glass cards over its body; the toolbar stays usable (Stop recording
//! included). meetings.py decides everything: each button sends the dialog's answer back and Python checks it
//! (consent before recording, an explicit Envoyer before any API request).

use rune::{El, FileDialogOptions, ScrollSpec, TextEdit, col, el, row, text, text_input};
use serde_json::{Value, json};

use crate::meetings::Meetings;
use crate::notes::button;
use crate::protocol::{Dialog, Out, emit};
use crate::settings::switch;
use crate::theme;

/// What is typed or chosen in the open dialog: kept while Python refreshes it, reset when another opens.
#[derive(Default)]
pub struct Draft {
    pub id: String,
    pub title: TextEdit,
    pub name: TextEdit,
    pub text: TextEdit,
    pub new_speaker: TextEdit,
    pub target: TextEdit,
    pub microphone: String,
    pub output: String,
    pub speaker: String,
    pub informed: bool,
    pub live_minutes: bool,
    pub include: bool,
    pub merge: bool,
}

impl Draft {
    pub fn follow(&mut self, dialog: Option<&Dialog>) {
        match dialog {
            None => *self = Draft::default(),
            Some(d) if d.id != self.id => {
                *self = Draft {
                    id: d.id.clone(),
                    name: TextEdit::new(d.name.clone()),
                    text: TextEdit::new(if d.kind == "edit" { d.text.clone() } else { String::new() }),
                    microphone: d.microphone.clone(),
                    output: d.output.clone(),
                    speaker: d.speaker.clone(),
                    live_minutes: d.live_minutes,
                    include: !d.duplicate,
                    ..Draft::default()
                }
            }
            Some(_) => {}
        }
    }
}

fn reply(id: &str, answer: Value) {
    emit(&Out::MeetingDialog { id: id.to_string(), answer });
}

/// A button answering the open dialog with `answer`.
fn answer_button(label: &str, primary: bool, answer: Value) -> El {
    button(label, primary, move |s: &mut Meetings, _| reply(&s.draft.id, answer.clone()))
}

fn input(edit: &TextEdit, route: impl for<'a> Fn(&'a mut Meetings) -> &'a mut TextEdit + 'static) -> El {
    text_input(edit, theme::body()).single_line().on_edit(route)
        .w_full().px(10.0).py(7.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink())
}

fn label(t: &str) -> El {
    text(t.to_string()).font(theme::meta()).color(theme::muted())
}

fn prose(t: &str) -> El {
    text(t.to_string()).font(theme::body()).color(theme::ink()).wrap().w_full()
}

/// A long read-only text (the request to send, a translation) in its own scroll area.
fn page(t: &str, height: f32, mono: bool) -> El {
    let font = if mono { theme::meta().family(rune::tok::Family::Mono) } else { theme::body() };
    col().w_full().padding(10.0).radius(theme::R_CONTROL).fill(theme::ground())
        .child(text(t.to_string()).font(font).color(theme::ink()).wrap().w_full())
        .scroll(ScrollSpec { stick_bottom: false }).h(height)
}

fn toggle(t: &str, on: bool, flip: fn(&mut Meetings)) -> El {
    row().w_full().gap(10.0).center_y()
        .child(switch(on, t, move |s: &mut Meetings, _| flip(s)))
        .child(text(t.to_string()).font(theme::body()).color(theme::ink()).wrap().grow(1.0).min_w(0.0))
}

/// Selectable rows (devices, speakers); `pick` stores the chosen value in the draft.
fn choices(options: Vec<(String, String)>, current: &str, pick: fn(&mut Meetings, String)) -> El {
    col().w_full().gap(2.0).children(options.into_iter().map(|(value, shown)| {
        let selected = value == current;
        let line = row().key(format!("choice-{value}")).w_full().px(10.0).py(5.0).radius(theme::R_CONTROL)
            .role("radio").label(shown.clone())
            .child(text(shown).font(theme::meta()).color(if selected { theme::ink() } else { theme::muted() }).truncate())
            .on_press_tx(move |s: &mut Meetings, _| pick(s, value.clone()));
        if selected { line.fill(theme::selection()) } else { line.hover_fill(theme::panel_hover()) }
    }))
    .scroll(ScrollSpec { stick_bottom: false }).max_h(112.0)
}

fn device(name: &str) -> String {
    if name.is_empty() { "Par défaut (Windows)".into() } else { name.to_string() }
}

fn actions(buttons: Vec<El>) -> El {
    row().w_full().gap(8.0).pt(4.0).justify_end().children(buttons)
}

fn preflight(s: &Meetings, d: &Dialog) -> El {
    let devices = |list: &[String]| list.iter().map(|n| (n.clone(), device(n))).collect::<Vec<_>>();
    col().w_full().gap(8.0)
        .child(label("Titre"))
        .child(input(&s.draft.title, |s| &mut s.draft.title).placeholder("Réunion du jour".to_string(), theme::muted()))
        .child(label("Microphone"))
        .child(choices(devices(&d.microphones), &s.draft.microphone, |s, v| s.draft.microphone = v))
        .child(label("Son PC (sortie de Teams / Jabber)"))
        .child(choices(devices(&d.outputs), &s.draft.output, |s, v| s.draft.output = v))
        .child(text(d.status.clone()).font(theme::meta()).color(theme::focus()).wrap().w_full())
        .child(text(d.text.clone()).font(theme::meta()).color(theme::muted()).wrap().w_full())
        .child(toggle("Les participants sont informés de l’enregistrement.", s.draft.informed, |s| s.draft.informed = !s.draft.informed))
        .child(toggle("Préparer le CR en continu (chaque envoi de texte à confirmer)", s.draft.live_minutes,
                      |s| s.draft.live_minutes = !s.draft.live_minutes))
        .child(actions(vec![
            button("Tester les niveaux (5 s)", false, |s: &mut Meetings, _| {
                let d = &s.draft;
                reply(&d.id, json!({"action": "probe", "microphone": d.microphone, "output": d.output}));
            }),
            el().grow(1.0),
            answer_button("Annuler", false, json!({"action": "cancel"})),
            button("Démarrer l’enregistrement", true, |s: &mut Meetings, _| {
                let d = &s.draft;
                reply(&d.id, json!({"action": "start", "title": d.title.text.trim(), "microphone": d.microphone,
                                    "output": d.output, "informed": d.informed, "live_minutes": d.live_minutes}));
            }),
        ]))
}

fn edit(s: &Meetings, d: &Dialog) -> El {
    let speakers = d.speakers.iter().map(|c| (c.key.clone(), c.label.clone())).collect();
    let mut c = col().w_full().gap(8.0)
        .child(label("Attribuer à un intervenant existant (fusion) ou créer un nouvel intervenant (séparation)"))
        .child(choices(speakers, &s.draft.speaker, |s, v| s.draft.speaker = v))
        .child(input(&s.draft.new_speaker, |s| &mut s.draft.new_speaker)
            .placeholder("Nouvel intervenant (laisser vide pour garder le choix ci-dessus)".to_string(), theme::muted()))
        .child(label("Texte du passage"))
        .child(col().w_full().padding(10.0).radius(theme::R_CONTROL).fill(theme::ground())
            .child(text_input(&s.draft.text, theme::body()).on_edit(|s: &mut Meetings| &mut s.draft.text)
                .return_inserts_newline(true).w_full().color(theme::ink()))
            .scroll(ScrollSpec { stick_bottom: false }).h(120.0));
    if d.duplicate {
        c = c.child(toggle("Inclure ce passage dans le compte rendu (écho probable)", s.draft.include, |s| s.draft.include = !s.draft.include));
    }
    c.child(toggle("Réattribuer aussi tous les passages de cette voix (fusion)", s.draft.merge, |s| s.draft.merge = !s.draft.merge))
        .child(actions(vec![
            answer_button("Annuler", false, json!({"action": "cancel"})),
            button("Enregistrer", true, |s: &mut Meetings, _| {
                let d = &s.draft;
                reply(&d.id, json!({"action": "save", "speaker": d.speaker, "new_speaker": d.new_speaker.text.trim(),
                                    "text": d.text.text, "include": d.include, "merge": d.merge}));
            }),
        ]))
}

fn name(s: &Meetings, d: &Dialog) -> El {
    col().w_full().gap(8.0)
        .child(prose(&d.text))
        .child(input(&s.draft.name, |s| &mut s.draft.name))
        .child(actions(vec![
            answer_button("Annuler", false, json!({"action": "cancel"})),
            button("Enregistrer", true, |s: &mut Meetings, _| reply(&s.draft.id, json!({"name": s.draft.name.text.trim()}))),
        ]))
}

fn translate(s: &Meetings, d: &Dialog) -> El {
    let chips = row().gap(6.0).children(d.languages.iter().map(|language| {
        let pick = language.clone();
        button(language, false, move |s: &mut Meetings, _| s.draft.target = TextEdit::new(pick.clone()))
    }));
    let mut c = col().w_full().gap(8.0)
        .child(prose(&d.text))
        .child(label("Langue cible"))
        .child(input(&s.draft.target, |s| &mut s.draft.target).placeholder("English, Deutsch…".to_string(), theme::muted()))
        .child(chips);
    if let Some(last) = &d.last {
        c = c.child(row().child(answer_button(&format!("Ouvrir la dernière traduction ({last})"), false, json!({"action": "reopen"}))));
    }
    c.child(actions(vec![
        answer_button("Annuler", false, json!({"action": "cancel"})),
        button("Préparer la traduction…", true, |s: &mut Meetings, _| {
            reply(&s.draft.id, json!({"action": "start", "target": s.draft.target.text.trim()}))
        }),
    ]))
}

fn approve(d: &Dialog) -> El {
    col().w_full().gap(10.0)
        .child(prose(&d.text))
        .child(page(&d.body, 220.0, true))
        .child(actions(vec![
            answer_button(&d.stop, false, json!({"send": false})),
            answer_button("Envoyer cette requête", true, json!({"send": true})),
        ]))
}

fn translation(d: &Dialog) -> El {
    col().w_full().gap(10.0)
        .child(label(&d.text))
        .child(page(&d.body, 280.0, false))
        .child(actions(vec![
            answer_button("Copier pour Outlook", false, json!({"action": "copy"})),
            button("Exporter HTML…", false, |s: &mut Meetings, tx| {
                let id = s.draft.id.clone();
                let options = FileDialogOptions { title: "Exporter la traduction".into(), file_name: Some("traduction.html".into()),
                                                  ..FileDialogOptions::new().filter("Traduction HTML", &["html"]) };
                tx.save_file(options, move |_: &mut Meetings, result, _| {
                    if let Ok(Some(path)) = result {
                        reply(&id, json!({"action": "export", "path": path.to_string_lossy()}));
                    }
                });
            }),
            el().grow(1.0),
            answer_button("Fermer", true, json!({"action": "close"})),
        ]))
}

fn confirm(d: &Dialog) -> El {
    let ok = if d.ok.is_empty() { "OK".to_string() } else { d.ok.clone() };
    col().w_full().gap(10.0)
        .child(prose(&d.text))
        .child(actions(vec![answer_button("Annuler", false, json!({"ok": false})), answer_button(&ok, !d.danger, json!({"ok": true}))]))
}

fn message(d: &Dialog) -> El {
    col().w_full().gap(10.0).child(prose(&d.text)).child(actions(vec![answer_button("OK", true, json!({}))]))
}

/// The open dialog over the window's body, or nothing.
pub fn overlay(s: &Meetings) -> Option<El> {
    let d = s.state.dialog.as_ref()?;
    let content = match d.kind.as_str() {
        "preflight" => preflight(s, d),
        "edit" => edit(s, d),
        "name" => name(s, d),
        "translate" => translate(s, d),
        "approve" => approve(d),
        "translation" => translation(d),
        "confirm" => confirm(d),
        _ => message(d),
    };
    let card = col().key(format!("dialog-{}", d.id)).w(580.0).padding(20.0).gap(12.0).radius(16.0)
        .fill(theme::dialog_card()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom()).shadow(8.0, 24.0, theme::scrim())
        .role("dialog").label(d.title.clone())
        .child(text(d.title.clone()).font(theme::title()).color(theme::ink()))
        .child(content);
    Some(el().pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0)).fill(theme::scrim()).center().child(card.scroll(ScrollSpec { stick_bottom: false })))
}

/// The toolbar's import: the native file dialog, then the path to Python.
pub fn import_button(types: &[String]) -> El {
    let types = types.to_vec();
    button("Importer une réunion…", false, move |_: &mut Meetings, tx| {
        let extensions: Vec<&str> = types.iter().map(String::as_str).collect();
        let options = FileDialogOptions { title: "Importer une transcription ou un enregistrement de réunion".into(),
                                          ..FileDialogOptions::new().filter("Réunions", &extensions) };
        tx.open_file(options, |_: &mut Meetings, result, _| {
            if let Ok(Some(path)) = result {
                emit(&Out::MeetingImport { path: path.to_string_lossy().into_owned() });
            }
        });
    })
}

/// The minutes' HTML export: the native save dialog, then the destination to Python.
pub fn export_button() -> El {
    button("Exporter HTML…", false, |_: &mut Meetings, tx| {
        let options = FileDialogOptions { title: "Exporter le compte rendu".into(), file_name: Some("compte-rendu.html".into()),
                                          ..FileDialogOptions::new().filter("Mail HTML", &["html"]) };
        tx.save_file(options, |_: &mut Meetings, result, _| {
            if let Ok(Some(path)) = result {
                emit(&Out::MeetingExport { path: path.to_string_lossy().into_owned() });
            }
        });
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn dialog(id: &str, kind: &str) -> Dialog {
        Dialog { id: id.into(), kind: kind.into(), name: "Alex".into(), microphone: "Micro A".into(), live_minutes: true,
                 duplicate: true, ..Dialog::default() }
    }

    #[test]
    fn a_draft_survives_refreshes_and_resets_for_a_new_dialog() {
        let mut draft = Draft::default();
        draft.follow(Some(&dialog("a", "preflight")));
        assert_eq!((draft.microphone.as_str(), draft.live_minutes, draft.informed), ("Micro A", true, false));
        draft.informed = true;
        draft.title = TextEdit::new("Point hebdo");
        draft.follow(Some(&dialog("a", "preflight"))); // Python refreshed the levels
        assert!(draft.informed && draft.title.text == "Point hebdo");
        draft.follow(Some(&dialog("b", "name")));
        assert!(!draft.informed && draft.name.text == "Alex" && !draft.include);
        draft.follow(None);
        assert!(draft.id.is_empty());
    }
}
