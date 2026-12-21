use rune::El;
use serde_json::Value;

use crate::meetings::Meetings;
use crate::widgets::button;

use super::reply::reply;

/// A button answering the open dialog with `answer`.
pub(super) fn answer_button(label: &str, primary: bool, answer: Value) -> El {
    button(label, primary, move |s: &mut Meetings, _| reply(&s.draft.id, answer.clone()))
}
