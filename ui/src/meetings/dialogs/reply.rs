use serde_json::Value;

use crate::protocol::{Out, emit};

pub(super) fn reply(id: &str, answer: Value) {
    emit(&Out::MeetingDialog { id: id.to_string(), answer });
}
