use rune::{El, ScrollSpec, col, text_input};
use serde_json::json;

use crate::meetings::Meetings;
use crate::protocol::Dialog;
use crate::theme;
use crate::widgets::button;

use super::actions::actions;
use super::answer_button::answer_button;
use super::choices::choices;
use super::input::input;
use super::label::label;
use super::reply::reply;
use super::toggle::toggle;

pub(super) fn edit(s: &Meetings, d: &Dialog) -> El {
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
