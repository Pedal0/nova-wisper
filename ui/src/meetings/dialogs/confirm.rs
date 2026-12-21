use rune::{El, col};
use serde_json::json;

use crate::protocol::Dialog;

use super::actions::actions;
use super::answer_button::answer_button;
use super::prose::prose;

pub(super) fn confirm(d: &Dialog) -> El {
    let ok = if d.ok.is_empty() { "OK".to_string() } else { d.ok.clone() };
    col().w_full().gap(10.0)
        .child(prose(&d.text))
        .child(actions(vec![answer_button("Annuler", false, json!({"ok": false})), answer_button(&ok, !d.danger, json!({"ok": true}))]))
}
