use rune::{El, col};
use serde_json::json;

use crate::protocol::Dialog;

use super::actions::actions;
use super::answer_button::answer_button;
use super::page::page;
use super::prose::prose;

pub(super) fn approve(d: &Dialog) -> El {
    col().w_full().gap(10.0)
        .child(prose(&d.text))
        .child(page(&d.body, 220.0, true))
        .child(actions(vec![
            answer_button(&d.stop, false, json!({"send": false})),
            answer_button("Envoyer cette requête", true, json!({"send": true})),
        ]))
}
