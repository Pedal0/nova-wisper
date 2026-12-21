use crate::protocol::emit;

use super::meetings::Meetings;

/// Runs after every turn (`App::turn_scope`).
pub fn after_turn(s: &mut Meetings) {
    if let Some(out) = s.typed() {
        emit(&out);
    }
}
