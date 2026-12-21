use rune::Tx;

use super::meetings::Meetings;

/// The window's poll: slides the tab drop to the selected tab; true while it moves.
pub fn poll(s: &mut Meetings, now: f64, _: &mut Tx) -> bool {
    s.drop.ease(s.state.tab, now)
}
