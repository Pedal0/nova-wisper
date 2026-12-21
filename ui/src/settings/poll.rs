use rune::Tx;

use super::settings::Settings;

/// The window's poll: slides the tab drop to the selected tab; true while it moves.
pub fn poll(s: &mut Settings, now: f64, _: &mut Tx) -> bool {
    s.drop.ease(s.tab, now)
}
