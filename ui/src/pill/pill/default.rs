use std::collections::VecDeque;

use crate::pill::phase::Phase;

use super::Pill;

impl Default for Pill {
    fn default() -> Self {
        Self {
            visible: false, width: 380.0, native: false, t: 0.0, last: 0.0, target: Vec::new(), shown: 0,
            next_char_at: 0.0, hide_at: None, clock: 0.0, phase: Phase::Listening, phase_at: 0.0, queue: VecDeque::new(),
            handle: None,
        }
    }
}
