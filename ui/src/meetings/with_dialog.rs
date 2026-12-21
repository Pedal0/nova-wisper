use super::meetings::Meetings;

pub(super) fn with_dialog(s: &mut Meetings, dialog: crate::protocol::Dialog) {
    s.state.dialog = Some(dialog);
    s.draft.follow(s.state.dialog.as_ref());
}
