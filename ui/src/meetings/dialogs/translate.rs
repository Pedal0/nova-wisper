use rune::{El, TextEdit, col, row};
use serde_json::json;

use crate::meetings::Meetings;
use crate::protocol::Dialog;
use crate::theme;
use crate::widgets::button;

use super::actions::actions;
use super::answer_button::answer_button;
use super::input::input;
use super::label::label;
use super::prose::prose;
use super::reply::reply;

pub(super) fn translate(s: &Meetings, d: &Dialog) -> El {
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
