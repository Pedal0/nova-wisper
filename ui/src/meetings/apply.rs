use rune::TextEdit;

use crate::protocol::MeetingsState;

use super::meetings::Meetings;

impl Meetings {
    pub fn apply(&mut self, mut state: MeetingsState) {
        if let Some(segments) = state.segments.take() {
            self.segments = segments;
        }
        if let Some(summary) = state.summary.take() {
            self.summary_for = state.selected.clone();
            self.sent = summary.clone();
            self.summary = TextEdit::new(summary);
        }
        self.state = state;
        self.draft.follow(self.state.dialog.as_ref());
    }
}
