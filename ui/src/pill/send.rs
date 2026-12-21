use rune::OverlayHandle;

use crate::protocol::In;

use super::apply_visibility::apply_visibility;
use super::constants::{FRAME, HEIGHT, RISE};
use super::now::now;
use super::pill::Pill;

/// Applies a pill message from the stdin thread.
pub fn send(pill: &OverlayHandle<Pill>, msg: In) {
    if let In::PillConfig { width } = msg {
        pill.resize((width, HEIGHT + RISE));
    }
    pill.update(move |s, tx| {
        if let Some(visible) = s.apply(&msg, now()) {
            apply_visibility(s, visible);
        }
        tx.wake_after(FRAME);
    });
}
