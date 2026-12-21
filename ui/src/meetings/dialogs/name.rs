use rune::{El, col};
use serde_json::json;

use crate::meetings::Meetings;
use crate::protocol::Dialog;
use crate::widgets::button;

use super::actions::actions;
use super::answer_button::answer_button;
use super::input::input;
use super::prose::prose;
use super::reply::reply;

pub(super) fn name(s: &Meetings, d: &Dialog) -> El {
    col().w_full().gap(8.0)
        .child(prose(&d.text))
        .child(input(&s.draft.name, |s| &mut s.draft.name))
        .child(actions(vec![
            answer_button("Annuler", false, json!({"action": "cancel"})),
            button("Enregistrer", true, |s: &mut Meetings, _| reply(&s.draft.id, json!({"name": s.draft.name.text.trim()}))),
        ]))
}
