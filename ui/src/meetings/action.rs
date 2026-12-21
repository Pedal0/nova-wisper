use rune::El;

use crate::protocol::{Out, emit};
use crate::widgets::button;

use super::meetings::Meetings;

pub(super) fn action(label: &str, id: &'static str, primary: bool) -> El {
    button(label, primary, move |_: &mut Meetings, _| emit(&Out::MeetingAction { id: id.into() }))
}
