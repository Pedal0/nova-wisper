use rune::{El, col};
use serde_json::json;

use crate::protocol::Dialog;

use super::actions::actions;
use super::answer_button::answer_button;
use super::prose::prose;

pub(super) fn message(d: &Dialog) -> El {
    col().w_full().gap(10.0).child(prose(&d.text)).child(actions(vec![answer_button("OK", true, json!({}))]))
}
