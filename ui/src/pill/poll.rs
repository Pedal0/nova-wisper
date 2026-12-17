use rune::Tx;

use super::apply_visibility::apply_visibility;
use super::constants::FRAME;
use super::now::now;
use super::pill::Pill;

/// Overlay poll: typing, the flash timer, the fade and the bars at 60 fps while shown, idle otherwise.
pub fn poll(s: &mut Pill, _: f64, tx: &mut Tx) -> bool {
    if let Some(visible) = s.tick(now()) {
        apply_visibility(s, visible);
    }
    if s.native {
        tx.wake_after(FRAME);
    }
    s.native
}
