use crate::protocol::{Out, emit};

use super::meetings::Meetings;

pub fn on_close(_: &mut Meetings, _: &mut rune::Tx) {
    emit(&Out::MeetingAction { id: "hide".into() });
}
