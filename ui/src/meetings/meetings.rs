use rune::TextEdit;

use crate::protocol::{MeetingsState, Segment};

#[derive(Default)]
pub struct Meetings {
    pub state: MeetingsState,
    pub segments: Vec<Segment>,
    pub summary: TextEdit,
    /// The summary as Python last knew it; a difference after a turn is the user's typing.
    pub(super) sent: String,
    /// The meeting whose text is in the editor: a click selects another before Python swaps the text.
    pub(super) summary_for: Option<String>,
    /// What is typed or chosen in the open dialog.
    pub draft: super::dialogs::Draft,
    /// The tab bar's glass drop, sliding to `state.tab`.
    pub drop: crate::lens::TabDrop,
}
