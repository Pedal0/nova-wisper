use crate::protocol::Out;

use super::meetings::Meetings;

impl Meetings {
    /// After each turn: the typed summary goes to Python, tagged with its meeting.
    pub fn typed(&mut self) -> Option<Out> {
        let id = self.summary_for.clone()?;
        if self.state.readonly || self.summary.text == self.sent {
            return None;
        }
        self.sent = self.summary.text.clone();
        Some(Out::MeetingSummary { id, text: self.sent.clone() })
    }
}
